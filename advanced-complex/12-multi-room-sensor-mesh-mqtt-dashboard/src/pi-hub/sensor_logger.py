"""
Multi-Room Sensor Mesh — MQTT subscriber, SQLite logger, and alert checker.

Subscribes to sensors/# for all ESP32 node readings, persists to SQLite,
and runs a background thread to detect dead nodes / out-of-range readings.
"""
import json
import sqlite3
import threading
import time
from datetime import datetime

import paho.mqtt.client as mqtt

import config

db_lock = threading.Lock()


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, room TEXT NOT NULL,
            temp_c REAL, humidity_pct REAL, motion INTEGER
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, room TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT
        )
    """)
    conn.commit()
    conn.close()


def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker (rc={rc})")
    client.subscribe("sensors/#")


def on_message(client, userdata, msg):
    parts = msg.topic.split("/")
    if len(parts) != 3:
        return
    _, room, _ = parts
    try:
        payload = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        return

    with db_lock:
        conn = sqlite3.connect(config.DB_PATH)
        conn.execute(
            "INSERT INTO readings (ts, room, temp_c, humidity_pct, motion) VALUES (?,?,?,?,?)",
            (
                datetime.now().isoformat(), room,
                payload.get("temp_c"), payload.get("humidity_pct"),
                int(bool(payload.get("motion"))),
            ),
        )
        conn.commit()
        conn.close()
    print(f"[{room}] {payload}")


def alert_checker_loop():
    while True:
        with db_lock:
            conn = sqlite3.connect(config.DB_PATH)
            rooms = [r[0] for r in conn.execute("SELECT DISTINCT room FROM readings")]
            for room in rooms:
                last = conn.execute(
                    "SELECT ts, temp_c FROM readings WHERE room=? ORDER BY ts DESC LIMIT 1", (room,)
                ).fetchone()
                if not last:
                    continue
                last_ts, temp_c = last
                age = (datetime.now() - datetime.fromisoformat(last_ts)).total_seconds()
                if age > config.NODE_TIMEOUT_SECONDS:
                    conn.execute(
                        "INSERT INTO alerts (ts, room, kind, detail) VALUES (?,?,?,?)",
                        (datetime.now().isoformat(), room, "offline", f"last seen {age:.0f}s ago"),
                    )
                    print(f"ALERT: {room} node offline ({age:.0f}s since last reading)")

                if temp_c is not None:
                    low, high = config.ROOM_TEMP_BOUNDS.get(room, config.ROOM_TEMP_BOUNDS["default"])
                    if temp_c < low or temp_c > high:
                        conn.execute(
                            "INSERT INTO alerts (ts, room, kind, detail) VALUES (?,?,?,?)",
                            (datetime.now().isoformat(), room, "out_of_range", f"{temp_c}C"),
                        )
                        print(f"ALERT: {room} temperature out of range ({temp_c}C)")
            conn.commit()
            conn.close()
        time.sleep(config.ALERT_CHECK_INTERVAL_SECONDS)


def main():
    init_db()
    threading.Thread(target=alert_checker_loop, daemon=True).start()

    client = mqtt.Client()
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=30)

    print("Sensor mesh logger running. Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
