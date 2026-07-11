"""
Home Automation Hub — automation rules engine (runs on the hub Pi).

Subscribes to all Zigbee device state topics and relay-node status
confirmations, evaluates automation rules, and publishes commands. Every
state change and rule firing is logged to home.db for the dashboard.
"""
import json
import sqlite3
from datetime import datetime, time as dtime

import paho.mqtt.client as mqtt
from astral import LocationInfo
from astral.sun import sun

import config

location = LocationInfo(latitude=config.LATITUDE, longitude=config.LONGITUDE)


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, topic TEXT NOT NULL, payload TEXT NOT NULL, kind TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def log_event(topic: str, payload: str, kind: str):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO events (ts, topic, payload, kind) VALUES (?, ?, ?, ?)",
        (datetime.now().isoformat(), topic, payload, kind),
    )
    conn.commit()
    conn.close()


def is_after_sunset() -> bool:
    try:
        s = sun(location.observer, date=datetime.now().date())
        return datetime.now().time() > s["sunset"].time() or datetime.now().time() < dtime(6, 0)
    except Exception:
        # Fallback if astral/timezone data is unavailable: treat 18:00-06:00 as "after sunset"
        now = datetime.now().time()
        return now > dtime(18, 0) or now < dtime(6, 0)


def evaluate_rules(client: mqtt.Client, device_id: str, state: dict):
    """Hand-written rule set — swap for a config-driven rules table for more devices."""
    if device_id == "hallway_motion" and state.get("motion") and is_after_sunset():
        publish_command(client, "hallway", "light", {"state": "on"})

    if device_id == "front_door_contact" and state.get("open"):
        publish_command(client, "entryway", "light", {"state": "on"})

    if device_id == "living_room_temp_sensor":
        temp = state.get("temperature_c")
        if temp is not None and temp > 27:
            publish_command(client, "living_room", "fan", {"state": "on"})
        elif temp is not None and temp < 24:
            publish_command(client, "living_room", "fan", {"state": "off"})


def publish_command(client: mqtt.Client, room: str, device: str, payload: dict):
    topic = f"home/{room}/{device}/set"
    client.publish(topic, json.dumps(payload))
    log_event(topic, json.dumps(payload), "command")
    print(f"Rule fired -> {topic}: {payload}")


def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker (rc={rc})")
    client.subscribe("zigbee/#")
    client.subscribe("home/+/+/status")


def on_message(client, userdata, msg):
    payload_str = msg.payload.decode()
    try:
        payload = json.loads(payload_str)
    except json.JSONDecodeError:
        payload = {}

    if msg.topic.startswith("zigbee/"):
        device_id = msg.topic.split("/")[1]
        log_event(msg.topic, payload_str, "zigbee_state")
        evaluate_rules(client, device_id, payload)
    elif msg.topic.endswith("/status"):
        log_event(msg.topic, payload_str, "relay_status")


def main():
    init_db()
    client = mqtt.Client()
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=30)
    print("Rules engine running. Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
