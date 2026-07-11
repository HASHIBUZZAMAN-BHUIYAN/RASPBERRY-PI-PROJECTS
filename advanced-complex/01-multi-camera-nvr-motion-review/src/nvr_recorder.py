"""
Multi-Camera NVR — capture, motion-detect, and clip-write engine.

One capture thread + one motion-detection thread per camera, all feeding a
single DB-writer thread over a thread-safe queue. Run alongside
dashboard_app.py (separate process) for the web review UI.
"""
import collections
import os
import queue
import sqlite3
import threading
import time
from datetime import datetime

import cv2
import numpy as np

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

import config

db_queue: "queue.Queue[tuple]" = queue.Queue()
shutdown_event = threading.Event()


def init_db():
    os.makedirs(config.STORAGE_DIR, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            camera TEXT NOT NULL,
            started_at TEXT NOT NULL,
            clip_path TEXT NOT NULL,
            thumb_path TEXT NOT NULL,
            duration_sec REAL
        )
    """)
    conn.commit()
    conn.close()


def db_writer_worker():
    """Single dedicated writer avoids sqlite3 cross-thread contention."""
    conn = sqlite3.connect(config.DB_PATH)
    while not shutdown_event.is_set() or not db_queue.empty():
        try:
            row = db_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        conn.execute(
            "INSERT INTO events (camera, started_at, clip_path, thumb_path, duration_sec) "
            "VALUES (?, ?, ?, ?, ?)",
            row,
        )
        conn.commit()
        db_queue.task_done()
    conn.close()


class CameraWorker:
    """Owns capture, ring buffer, motion detection, and clip writing for one camera."""

    def __init__(self, name: str, source):
        self.name = name
        self.source = source
        self.led_pin = config.CAMERA_LED_PINS.get(name)
        buffer_len = config.TARGET_FPS * config.PRE_ROLL_SECONDS
        self.ring_buffer = collections.deque(maxlen=buffer_len)
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=300, varThreshold=40, detectShadows=False
        )
        self.recording = False
        self.last_motion_time = 0.0
        self.writer = None
        self.clip_start = None
        self.clip_path = None

        if GPIO_AVAILABLE and self.led_pin:
            GPIO.setup(self.led_pin, GPIO.OUT, initial=GPIO.LOW)

    def set_led(self, state: bool):
        if GPIO_AVAILABLE and self.led_pin:
            GPIO.output(self.led_pin, GPIO.HIGH if state else GPIO.LOW)

    def run(self):
        cap = cv2.VideoCapture(self.source)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

        frame_idx = 0
        while not shutdown_event.is_set():
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.5)
                continue

            self.ring_buffer.append(frame)
            frame_idx += 1

            if frame_idx % config.MOTION_CHECK_EVERY_N_FRAMES == 0:
                self._check_motion(frame)

            if self.recording:
                self.writer.write(frame)
                if time.time() - self.last_motion_time > config.COOLDOWN_SECONDS:
                    self._finalize_clip()

            time.sleep(1.0 / config.TARGET_FPS)

        if self.recording:
            self._finalize_clip()
        cap.release()

    def _check_motion(self, frame):
        mask = self.bg_subtractor.apply(frame)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        motion_found = any(cv2.contourArea(c) > config.MOTION_MIN_AREA for c in contours)

        if motion_found:
            self.last_motion_time = time.time()
            if not self.recording:
                self._start_clip()

    def _start_clip(self):
        self.recording = True
        self.set_led(True)
        self.clip_start = datetime.now()
        ts = self.clip_start.strftime("%Y%m%d_%H%M%S")
        self.clip_path = os.path.join(config.STORAGE_DIR, f"{self.name}_{ts}.mp4")
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        self.writer = cv2.VideoWriter(
            self.clip_path, fourcc, config.TARGET_FPS,
            (config.FRAME_WIDTH, config.FRAME_HEIGHT),
        )
        # flush the pre-roll buffer into the clip immediately
        for buffered_frame in list(self.ring_buffer):
            self.writer.write(buffered_frame)

    def _finalize_clip(self):
        self.writer.release()
        self.set_led(False)
        thumb_path = self.clip_path.replace(".mp4", ".jpg")
        if self.ring_buffer:
            cv2.imwrite(thumb_path, self.ring_buffer[-1])
        duration = (datetime.now() - self.clip_start).total_seconds()
        db_queue.put((
            self.name, self.clip_start.isoformat(), self.clip_path, thumb_path, duration,
        ))
        print(f"[{self.name}] clip saved: {self.clip_path} ({duration:.1f}s)")
        self.recording = False
        self.writer = None


def main():
    init_db()
    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)

    writer_thread = threading.Thread(target=db_writer_worker, daemon=True)
    writer_thread.start()

    workers = [CameraWorker(name, src) for name, src in config.CAMERA_SOURCES.items()]
    threads = [threading.Thread(target=w.run, daemon=True) for w in workers]
    for t in threads:
        t.start()

    print(f"NVR running with {len(workers)} camera(s). Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Shutting down...")
        shutdown_event.set()
        for t in threads:
            t.join(timeout=5)
        writer_thread.join(timeout=5)
        if GPIO_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
