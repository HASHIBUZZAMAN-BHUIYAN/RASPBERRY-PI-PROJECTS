#!/usr/bin/env python3
"""
AI Security Camera with Motion Alerts
-------------------------------------------
A PIR sensor wakes the camera pipeline; OpenCV frame-differencing
confirms real motion; a HOG+SVM person detector filters out non-person
triggers; confirmed events save a clip + snapshot and push a Telegram
alert.

Wiring (BCM numbering):
    GPIO4  -> PIR sensor OUT (wake trigger)
    GPIO17 -> Status LED (lit while actively recording)
"""
import csv
import os
import time

import cv2
import numpy as np
import requests
from gpiozero import LED, MotionSensor
from picamera2 import Picamera2

# --- Placeholders: create a bot with @BotFather and fill these in ---
TELEGRAM_BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
TELEGRAM_CHAT_ID = "YOUR_TELEGRAM_CHAT_ID"

PIR_PIN = 4
STATUS_LED_PIN = 17

CLIP_SECONDS = 8
FRAME_SIZE = (640, 480)
MOTION_AREA_THRESHOLD = 2000  # min contour area (px) to count as real motion
CLIPS_DIR = os.path.join(os.path.dirname(__file__), "clips")
CSV_PATH = os.path.join(os.path.dirname(__file__), "events.csv")

pir = MotionSensor(PIR_PIN)
status_led = LED(STATUS_LED_PIN)

hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def ensure_dirs():
    os.makedirs(CLIPS_DIR, exist_ok=True)
    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(["timestamp", "clip_file", "snapshot_file"])


def frame_has_motion(prev_gray, gray):
    """Background-subtraction style frame diff to confirm real motion
    before spending CPU on the (slower) person detector."""
    delta = cv2.absdiff(prev_gray, gray)
    thresh = cv2.threshold(delta, 25, 255, cv2.THRESH_BINARY)[1]
    thresh = cv2.dilate(thresh, None, iterations=2)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return any(cv2.contourArea(c) > MOTION_AREA_THRESHOLD for c in contours)


def frame_has_person(frame_bgr):
    """HOG+SVM pedestrian detector -- filters out non-person motion
    like a cat, blowing leaves, or headlight glare."""
    small = cv2.resize(frame_bgr, (320, 240))
    boxes, weights = hog.detectMultiScale(small, winStride=(8, 8))
    return len(boxes) > 0


def send_telegram_alert(snapshot_path):
    if TELEGRAM_BOT_TOKEN.startswith("YOUR_"):
        print("Telegram not configured -- skipping push alert.")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
    try:
        with open(snapshot_path, "rb") as photo:
            requests.post(
                url,
                data={"chat_id": TELEGRAM_CHAT_ID, "caption": "Person detected!"},
                files={"photo": photo},
                timeout=15,
            )
    except requests.RequestException as err:
        print(f"Telegram alert failed: {err}")


def record_event(picam2):
    """Records a short clip once a person is confirmed, saves a
    snapshot, logs the event, and sends an alert."""
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    clip_path = os.path.join(CLIPS_DIR, f"event_{timestamp}.mp4")
    snapshot_path = os.path.join(CLIPS_DIR, f"event_{timestamp}.jpg")

    status_led.on()
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(clip_path, fourcc, 15, FRAME_SIZE)

    first_frame = picam2.capture_array()
    cv2.imwrite(snapshot_path, cv2.cvtColor(first_frame, cv2.COLOR_RGB2BGR))

    end_time = time.time() + CLIP_SECONDS
    while time.time() < end_time:
        frame = picam2.capture_array()
        bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        writer.write(cv2.resize(bgr, FRAME_SIZE))

    writer.release()
    status_led.off()

    with open(CSV_PATH, "a", newline="") as f:
        csv.writer(f).writerow([timestamp, clip_path, snapshot_path])

    print(f"Event saved: {clip_path}")
    send_telegram_alert(snapshot_path)


def main():
    ensure_dirs()
    picam2 = Picamera2()
    config = picam2.create_video_configuration(main={"size": FRAME_SIZE})
    picam2.configure(config)
    picam2.start()
    time.sleep(2)  # let auto-exposure settle

    print("AI security camera armed. Waiting for PIR trigger (Ctrl+C to exit)...")
    try:
        while True:
            pir.wait_for_motion()
            print("PIR triggered -- confirming with vision pipeline...")

            prev_frame = picam2.capture_array()
            prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_RGB2GRAY)

            confirmed = False
            for _ in range(10):  # check a few frames over ~1s for real motion
                frame = picam2.capture_array()
                gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
                if frame_has_motion(prev_gray, gray) and frame_has_person(
                    cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                ):
                    confirmed = True
                    break
                prev_gray = gray
                time.sleep(0.1)

            if confirmed:
                record_event(picam2)
            else:
                print("No person confirmed -- ignoring false trigger.")

            pir.wait_for_no_motion()
    except KeyboardInterrupt:
        pass
    finally:
        picam2.stop()
        status_led.off()
        print("\nSecurity camera stopped.")


if __name__ == "__main__":
    main()
