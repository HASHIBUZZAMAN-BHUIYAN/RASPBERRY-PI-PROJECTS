"""
Multi-Zone Irrigation Controller — hub scheduler.

Subscribes to per-zone moisture readings from remote ESP32 nodes, checks a
weather API + optional local rain sensor, and opens/closes zone valves on
a closed-loop, schedule-driven basis. Logs every decision to SQLite.
"""
import json
import sqlite3
import threading
import time
from datetime import datetime

import paho.mqtt.client as mqtt
import requests

import config

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

latest_moisture = {}
moisture_lock = threading.Lock()
watered_today = set()


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS moisture_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, zone TEXT NOT NULL, moisture_pct REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS watering_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, zone TEXT NOT NULL, action TEXT NOT NULL, reason TEXT
        )
    """)
    conn.commit()
    conn.close()


def log_watering(zone: str, action: str, reason: str):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO watering_log (ts, zone, action, reason) VALUES (?,?,?,?)",
        (datetime.now().isoformat(), zone, action, reason),
    )
    conn.commit()
    conn.close()


def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker (rc={rc})")
    client.subscribe("irrigation/+/moisture")


def on_message(client, userdata, msg):
    zone = msg.topic.split("/")[1]
    try:
        payload = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        return
    moisture = payload.get("moisture_pct")
    if moisture is None:
        return

    with moisture_lock:
        latest_moisture[zone] = moisture

    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO moisture_readings (ts, zone, moisture_pct) VALUES (?,?,?)",
        (datetime.now().isoformat(), zone, moisture),
    )
    conn.commit()
    conn.close()
    print(f"[{zone}] moisture = {moisture}%")


def rain_expected() -> bool:
    if not config.WEATHER_API_KEY:
        return False
    try:
        resp = requests.get(
            "https://api.openweathermap.org/data/2.5/forecast",
            params={
                "lat": config.WEATHER_LAT, "lon": config.WEATHER_LON,
                "appid": config.WEATHER_API_KEY, "cnt": 4,
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        probs = [item.get("pop", 0) for item in data.get("list", [])]
        return bool(probs) and max(probs) > config.RAIN_PROBABILITY_SKIP_THRESHOLD
    except requests.RequestException as e:
        print(f"Weather API check failed (failing open, ignoring rain check): {e}")
        return False


def rain_sensor_triggered() -> bool:
    if not GPIO_AVAILABLE:
        return False
    return GPIO.input(config.RAIN_SENSOR_PIN) == GPIO.HIGH


def open_zone_valve(zone: str, duration_minutes: int):
    pin = config.ZONE_RELAY_PINS[zone]
    if GPIO_AVAILABLE:
        GPIO.output(pin, GPIO.HIGH)
    print(f"[{zone}] valve OPEN for {duration_minutes} min")
    threading.Timer(duration_minutes * 60, close_zone_valve, args=[zone]).start()


def close_zone_valve(zone: str):
    pin = config.ZONE_RELAY_PINS[zone]
    if GPIO_AVAILABLE:
        GPIO.output(pin, GPIO.LOW)
    print(f"[{zone}] valve CLOSED")


def scheduler_loop():
    while True:
        now = datetime.now()
        today_key = now.strftime("%Y-%m-%d")

        for zone, schedule in config.ZONE_SCHEDULE.items():
            watered_key = f"{zone}_{today_key}"
            if now.hour == schedule["hour"] and watered_key not in watered_today:
                with moisture_lock:
                    moisture = latest_moisture.get(zone)

                if moisture is None:
                    log_watering(zone, "skipped", "no_moisture_data")
                elif moisture >= schedule["moisture_target_pct"]:
                    log_watering(zone, "skipped", f"moisture_ok:{moisture}%")
                elif rain_sensor_triggered():
                    log_watering(zone, "skipped", "rain_sensor_active")
                elif rain_expected():
                    log_watering(zone, "skipped", "rain_forecast")
                else:
                    open_zone_valve(zone, schedule["duration_minutes"])
                    log_watering(zone, "watered", f"moisture_low:{moisture}%")

                watered_today.add(watered_key)

        time.sleep(60)


def main():
    init_db()
    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        for pin in config.ZONE_RELAY_PINS.values():
            GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.RAIN_SENSOR_PIN, GPIO.IN)

    threading.Thread(target=scheduler_loop, daemon=True).start()

    client = mqtt.Client()
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=30)

    print("Irrigation scheduler running. Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
