"""
Wildlife Camera Species Classifier — main capture + classification engine.

PIR interrupt -> day/night check -> burst capture -> sharpest-frame select
-> TFLite species classification -> SQLite log. See architecture.md.
"""
import os
import sqlite3
import threading
import time
from datetime import datetime

import cv2

import config
from classifier import SpeciesClassifier, sharpness_score

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

try:
    from picamera2 import Picamera2
    PICAM_AVAILABLE = True
except ImportError:
    PICAM_AVAILABLE = False

camera = None
classifier = None
capture_in_progress = threading.Lock()


def init_db():
    os.makedirs(config.IMAGES_DIR, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sightings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, species TEXT NOT NULL, confidence REAL NOT NULL,
            night_mode INTEGER NOT NULL, image_path TEXT
        )
    """)
    conn.commit()
    conn.close()


def is_dark() -> bool:
    """RC-discharge timing trick: longer discharge time = darker (higher LDR resistance)."""
    if not GPIO_AVAILABLE:
        return False
    GPIO.setup(config.LDR_PIN, GPIO.OUT)
    GPIO.output(config.LDR_PIN, GPIO.LOW)
    time.sleep(0.1)
    GPIO.setup(config.LDR_PIN, GPIO.IN)

    start = time.time()
    while GPIO.input(config.LDR_PIN) == GPIO.LOW:
        if time.time() - start > config.DARK_THRESHOLD_SECONDS:
            break
    return (time.time() - start) >= config.DARK_THRESHOLD_SECONDS


def capture_burst() -> list:
    frames = []
    for _ in range(config.BURST_FRAME_COUNT):
        if PICAM_AVAILABLE:
            frame = camera.capture_array()
        else:
            ok, frame = camera.read()
            if not ok:
                continue
        frames.append(frame)
        time.sleep(config.BURST_INTERVAL_SECONDS)
    return frames


def process_trigger():
    if not capture_in_progress.acquire(blocking=False):
        return  # a capture is already underway, ignore re-trigger

    try:
        night_mode = is_dark()
        if night_mode and GPIO_AVAILABLE:
            GPIO.output(config.IR_LED_PIN, GPIO.HIGH)
            time.sleep(0.2)  # let IR LEDs stabilize

        frames = capture_burst()

        if night_mode and GPIO_AVAILABLE:
            GPIO.output(config.IR_LED_PIN, GPIO.LOW)

        if not frames:
            return

        best_frame = max(frames, key=sharpness_score)
        species, confidence = classifier.classify(best_frame)
        if confidence < config.MIN_CONFIDENCE:
            species = "unidentified"

        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        image_path = os.path.join(config.IMAGES_DIR, f"{species}_{ts}.jpg")
        cv2.imwrite(image_path, best_frame)

        conn = sqlite3.connect(config.DB_PATH)
        conn.execute(
            "INSERT INTO sightings (ts, species, confidence, night_mode, image_path) "
            "VALUES (?,?,?,?,?)",
            (datetime.now().isoformat(), species, confidence, int(night_mode), image_path),
        )
        conn.commit()
        conn.close()

        print(f"Sighting: {species} (confidence {confidence:.2f}, night={night_mode})")
    finally:
        capture_in_progress.release()


def on_pir_trigger(channel):
    threading.Thread(target=process_trigger, daemon=True).start()


def main():
    global camera, classifier
    init_db()
    classifier = SpeciesClassifier()

    if PICAM_AVAILABLE:
        camera = Picamera2()
        camera.configure(camera.create_still_configuration())
        camera.start()
    else:
        camera = cv2.VideoCapture(0)

    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(config.PIR_PIN, GPIO.IN)
        GPIO.setup(config.IR_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.STATUS_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.add_event_detect(config.PIR_PIN, GPIO.RISING, callback=on_pir_trigger, bouncetime=2000)

    print("Wildlife camera running. Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        if PICAM_AVAILABLE:
            camera.stop()
        else:
            camera.release()
        if GPIO_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
