"""
CV Quality-Inspection Line — main inspection engine.

A break-beam GPIO interrupt triggers a frame capture + TFLite classification
on a worker thread (so the interrupt callback never blocks), then drives the
reject servo and logs every inspection to SQLite.
"""
import os
import sqlite3
import threading
import time
from datetime import datetime

import cv2

import config
from classifier import DefectClassifier

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

camera = None
classifier = None
servo_pwm = None


def init_db():
    os.makedirs(config.REJECTS_DIR, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS inspections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, label TEXT NOT NULL, confidence REAL NOT NULL,
            action TEXT NOT NULL, image_path TEXT
        )
    """)
    conn.commit()
    conn.close()


def set_servo_angle(angle: int):
    if not GPIO_AVAILABLE:
        return
    duty = 2.5 + (angle / 180.0) * 10.0
    servo_pwm.ChangeDutyCycle(duty)
    time.sleep(config.REJECT_SERVO_HOLD_SECONDS)
    servo_pwm.ChangeDutyCycle(0)  # stop sending pulses to avoid servo jitter


def process_item():
    """Runs off the interrupt thread: capture, classify, actuate, log."""
    ok, frame = camera.read()
    if not ok:
        print("Camera read failed")
        return

    label, confidence = classifier.classify(frame)
    is_defect = (label != "good") or (confidence < config.MIN_CONFIDENCE)
    action = "reject" if is_defect else "pass"

    image_path = None
    if is_defect:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        image_path = os.path.join(config.REJECTS_DIR, f"{label}_{ts}.jpg")
        cv2.imwrite(image_path, frame)
        set_servo_angle(config.REJECT_SERVO_ANGLE)
        if GPIO_AVAILABLE:
            GPIO.output(config.REJECT_LED_PIN, GPIO.HIGH)
            time.sleep(0.3)
            GPIO.output(config.REJECT_LED_PIN, GPIO.LOW)
    else:
        set_servo_angle(config.PASS_SERVO_ANGLE)
        if GPIO_AVAILABLE:
            GPIO.output(config.PASS_LED_PIN, GPIO.HIGH)
            time.sleep(0.3)
            GPIO.output(config.PASS_LED_PIN, GPIO.LOW)

    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO inspections (ts, label, confidence, action, image_path) VALUES (?,?,?,?,?)",
        (datetime.now().isoformat(), label, confidence, action, image_path),
    )
    conn.commit()
    conn.close()

    print(f"[{action.upper()}] {label} (confidence {confidence:.2f})")


def on_item_detected(channel):
    threading.Thread(target=process_item, daemon=True).start()


def main():
    global camera, classifier, servo_pwm
    init_db()

    camera = cv2.VideoCapture(0)
    classifier = DefectClassifier()

    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(config.BREAK_BEAM_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(config.SERVO_PIN, GPIO.OUT)
        GPIO.setup(config.PASS_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.REJECT_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        servo_pwm = GPIO.PWM(config.SERVO_PIN, 50)
        servo_pwm.start(0)
        GPIO.add_event_detect(
            config.BREAK_BEAM_PIN, GPIO.FALLING,
            callback=on_item_detected, bouncetime=300,
        )

    print("Inspection line running. Break the beam to simulate an item. Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        camera.release()
        if GPIO_AVAILABLE:
            servo_pwm.stop()
            GPIO.cleanup()


if __name__ == "__main__":
    main()
