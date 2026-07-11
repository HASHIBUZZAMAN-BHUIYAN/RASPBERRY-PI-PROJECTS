"""
Facial-Recognition Access Control — main recognition + door-actuation loop.

Continuously samples the camera for a face, compares its embedding against
enrolled users, and actuates the door strike relay on a match. Every attempt
is logged to an SQLCipher-encrypted access_log.db.
"""
import os
import pickle
import sqlite3
import time
from datetime import datetime

import cv2
import face_recognition
import numpy as np

import config
from db import get_access_log_conn

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False


def load_enrolled_users():
    if not os.path.exists(config.USERS_DB_PATH):
        return {}
    conn = sqlite3.connect(config.USERS_DB_PATH)
    rows = conn.execute("SELECT name, embedding FROM users").fetchall()
    conn.close()
    return {name: pickle.loads(blob) for name, blob in rows}


def open_door():
    if GPIO_AVAILABLE:
        GPIO.output(config.DOOR_RELAY_PIN, GPIO.HIGH)
        GPIO.output(config.GRANTED_LED_PIN, GPIO.HIGH)
    time.sleep(config.DOOR_OPEN_SECONDS)
    if GPIO_AVAILABLE:
        GPIO.output(config.DOOR_RELAY_PIN, GPIO.LOW)
        GPIO.output(config.GRANTED_LED_PIN, GPIO.LOW)


def deny_access():
    if GPIO_AVAILABLE:
        GPIO.output(config.DENIED_LED_PIN, GPIO.HIGH)
        GPIO.output(config.BUZZER_PIN, GPIO.HIGH)
    time.sleep(1.0)
    if GPIO_AVAILABLE:
        GPIO.output(config.DENIED_LED_PIN, GPIO.LOW)
        GPIO.output(config.BUZZER_PIN, GPIO.LOW)


def log_event(outcome: str, matched_user, distance, frame):
    os.makedirs(config.SNAPSHOTS_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    snapshot_path = os.path.join(config.SNAPSHOTS_DIR, f"{outcome}_{ts}.jpg")
    cv2.imwrite(snapshot_path, frame)

    conn = get_access_log_conn()
    conn.execute(
        "INSERT INTO events (ts, outcome, matched_user, distance, snapshot_path) VALUES (?,?,?,?,?)",
        (datetime.now().isoformat(), outcome, matched_user, distance, snapshot_path),
    )
    conn.commit()
    conn.close()


def on_exit_button(channel):
    print("Request-to-exit pressed — opening door.")
    open_door()


def main():
    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(config.DOOR_RELAY_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.GRANTED_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.DENIED_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.BUZZER_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.EXIT_BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.add_event_detect(
            config.EXIT_BUTTON_PIN, GPIO.FALLING, callback=on_exit_button, bouncetime=2000
        )

    camera = cv2.VideoCapture(0)
    print("Access controller running. Ctrl+C to stop.")
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                time.sleep(0.5)
                continue

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)

            if face_locations:
                enrolled = load_enrolled_users()  # reload each attempt to pick up new enrollments
                encodings = face_recognition.face_encodings(rgb_frame, face_locations)

                for encoding in encodings:
                    best_name, best_distance = None, 1.0
                    for name, known_embedding in enrolled.items():
                        distance = np.linalg.norm(known_embedding - encoding)
                        if distance < best_distance:
                            best_name, best_distance = name, distance

                    if best_name and best_distance < config.MATCH_THRESHOLD:
                        print(f"Access granted: {best_name} (distance {best_distance:.3f})")
                        log_event("granted", best_name, best_distance, frame)
                        open_door()
                    else:
                        print(f"Access denied (closest distance {best_distance:.3f})")
                        log_event("denied", None, best_distance, frame)
                        deny_access()

            time.sleep(config.SCAN_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        camera.release()
        if GPIO_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
