"""
Perimeter Security Mesh — hub event correlator.

Subscribes to all satellite events, correlates across satellites (or
falls back to an on-hub HOG person-check for single-satellite events),
and escalates to the strobe/siren relay when activity is confirmed.
"""
import base64
import collections
import os
import sqlite3
import threading
import time
from datetime import datetime

import cv2
import numpy as np
import paho.mqtt.client as mqtt

import config

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

recent_events = collections.defaultdict(list)   # node_id -> [timestamps]
events_lock = threading.Lock()
hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def init_db():
    os.makedirs(config.SNAPSHOTS_DIR, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, node_id TEXT NOT NULL, kind TEXT NOT NULL, snapshot_path TEXT
        )
    """)
    conn.commit()
    conn.close()


def log_event(node_id: str, kind: str, snapshot_path: str = None):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO events (ts, node_id, kind, snapshot_path) VALUES (?,?,?,?)",
        (datetime.now().isoformat(), node_id, kind, snapshot_path),
    )
    conn.commit()
    conn.close()


def save_snapshot(node_id: str, image_b64: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = os.path.join(config.SNAPSHOTS_DIR, f"{node_id}_{ts}.jpg")
    with open(path, "wb") as f:
        f.write(base64.b64decode(image_b64))
    return path


def person_detected(image_path: str) -> bool:
    frame = cv2.imread(image_path)
    if frame is None:
        return False
    frame = cv2.resize(frame, (320, 240))
    boxes, _ = hog.detectMultiScale(frame, winStride=(8, 8))
    return len(boxes) > 0


def escalate(triggering_node: str):
    print(f"ESCALATION: perimeter alarm triggered by {triggering_node}")
    if GPIO_AVAILABLE:
        GPIO.output(config.STROBE_RELAY_PIN, GPIO.HIGH)
        GPIO.output(config.SIREN_RELAY_PIN, GPIO.HIGH)
    threading.Timer(config.ALARM_DURATION_SECONDS, deactivate_alarm).start()
    log_event(triggering_node, "confirmed")


def deactivate_alarm():
    if GPIO_AVAILABLE:
        GPIO.output(config.STROBE_RELAY_PIN, GPIO.LOW)
        GPIO.output(config.SIREN_RELAY_PIN, GPIO.LOW)


def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker (rc={rc})")
    client.subscribe("perimeter/+/event")


def on_message(client, userdata, msg):
    node_id = msg.topic.split("/")[1]
    import json
    try:
        payload = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        return

    snapshot_path = save_snapshot(node_id, payload.get("image_b64", ""))
    log_event(node_id, "raw", snapshot_path)
    print(f"Event from {node_id} at {snapshot_path}")

    now = time.time()
    with events_lock:
        recent_events[node_id].append(now)
        # Check if any OTHER node reported within the correlation window
        other_recent = any(
            other_node != node_id and any(now - t < config.CORRELATION_WINDOW_SECONDS for t in times)
            for other_node, times in recent_events.items()
        )
        # prune old entries
        for n in recent_events:
            recent_events[n] = [t for t in recent_events[n] if now - t < config.CORRELATION_WINDOW_SECONDS]

    if other_recent:
        escalate(node_id)
    elif person_detected(snapshot_path):
        escalate(node_id)


def main():
    init_db()
    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(config.STROBE_RELAY_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.SIREN_RELAY_PIN, GPIO.OUT, initial=GPIO.LOW)

    client = mqtt.Client()
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=30)

    print("Perimeter correlator running. Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
