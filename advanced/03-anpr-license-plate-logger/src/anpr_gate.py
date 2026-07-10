#!/usr/bin/env python3
"""
ANPR License Plate Logger
--------------------------------
Detects candidate license-plate regions with classic OpenCV contour
analysis, reads them with Tesseract OCR, and opens a servo barrier for
allow-listed plates. Every attempt is logged to SQLite.

Wiring (BCM numbering):
    GPIO18 -> Barrier servo signal
    GPIO17 -> Green LED (access granted)
    GPIO27 -> Red LED (access denied)
"""
import re
import sqlite3
import time

import cv2
import pytesseract
from gpiozero import AngularServo, LED
from picamera2 import Picamera2

# Plate strings are noisy from OCR -- run a test pass, check plate_log.db
# for the raw detected text, then add the exact matching string here.
ALLOWED_PLATES = {"AB12CDE", "XY34ZZT"}

SERVO_PIN = 18
GREEN_LED_PIN = 17
RED_LED_PIN = 27

BARRIER_OPEN_ANGLE = 90
BARRIER_CLOSED_ANGLE = 0
BARRIER_HOLD_SECONDS = 5
SAME_PLATE_COOLDOWN_SECONDS = 15

DB_PATH_DEFAULT = "plate_log.db"

barrier = AngularServo(SERVO_PIN, min_angle=0, max_angle=180,
                        min_pulse_width=0.0005, max_pulse_width=0.0025)
green_led = LED(GREEN_LED_PIN)
red_led = LED(RED_LED_PIN)

_last_seen = {}  # plate_text -> last-processed timestamp, for cooldown


def init_db(path=DB_PATH_DEFAULT):
    conn = sqlite3.connect(path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS plate_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            plate_text TEXT NOT NULL,
            result TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn


def find_plate_candidates(frame_bgr):
    """Classic ANPR pre-filter: edge detection + contour analysis to
    find rectangular, plate-aspect-ratio regions -- no ML model needed
    for this stage, keeping it fast enough to run on every frame."""
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    blurred = cv2.bilateralFilter(gray, 11, 17, 17)
    edges = cv2.Canny(blurred, 30, 200)

    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:15]

    candidates = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        aspect_ratio = w / float(h) if h else 0
        # Typical plates are wide rectangles; filter obviously-wrong shapes.
        if 2.0 < aspect_ratio < 5.5 and w > 80:
            candidates.append((x, y, w, h))
    return candidates


def read_plate_text(frame_bgr, box):
    x, y, w, h = box
    crop = frame_bgr[y:y + h, x:x + w]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    raw_text = pytesseract.image_to_string(
        thresh, config="--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    )
    cleaned = re.sub(r"[^A-Z0-9]", "", raw_text.upper())
    return cleaned


def open_barrier():
    barrier.angle = BARRIER_OPEN_ANGLE
    time.sleep(BARRIER_HOLD_SECONDS)
    barrier.angle = BARRIER_CLOSED_ANGLE
    time.sleep(0.5)
    barrier.detach()


def handle_plate(conn, plate_text):
    now = time.time()
    if plate_text in _last_seen and now - _last_seen[plate_text] < SAME_PLATE_COOLDOWN_SECONDS:
        return  # avoid re-triggering repeatedly on the same still-in-frame plate
    _last_seen[plate_text] = now

    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    if plate_text in ALLOWED_PLATES:
        print(f"ACCESS GRANTED: {plate_text}")
        green_led.on()
        open_barrier()
        green_led.off()
        result = "GRANTED"
    else:
        print(f"ACCESS DENIED: {plate_text or '(unreadable)'}")
        for _ in range(3):
            red_led.on()
            time.sleep(0.2)
            red_led.off()
            time.sleep(0.2)
        result = "DENIED"

    conn.execute(
        "INSERT INTO plate_events (timestamp, plate_text, result) VALUES (?, ?, ?)",
        (timestamp, plate_text or "UNREADABLE", result),
    )
    conn.commit()


def main():
    conn = init_db()
    barrier.angle = BARRIER_CLOSED_ANGLE
    barrier.detach()

    picam2 = Picamera2()
    picam2.configure(picam2.create_video_configuration(main={"size": (1280, 720)}))
    picam2.start()
    time.sleep(2)

    print("ANPR gate running. Press Ctrl+C to exit.")
    try:
        while True:
            frame_rgb = picam2.capture_array()
            frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

            for box in find_plate_candidates(frame_bgr):
                plate_text = read_plate_text(frame_bgr, box)
                if len(plate_text) >= 5:  # skip obvious OCR noise/garbage
                    handle_plate(conn, plate_text)

            time.sleep(0.5)  # a few checks per second is plenty for a gate
    except KeyboardInterrupt:
        pass
    finally:
        picam2.stop()
        green_led.off()
        red_led.off()
        conn.close()
        print("\nANPR gate stopped.")


if __name__ == "__main__":
    main()
