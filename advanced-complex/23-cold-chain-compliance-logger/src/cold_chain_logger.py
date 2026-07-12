"""
Cold-Chain Compliance Logger — 1-Wire polling + hash-chained logging.

Polls every configured DS18B20 probe, checks thresholds (local buzzer/LED
+ best-effort webhook on breach), and appends a hash-chained record to
SQLite so any later alteration of historical data is detectable.
"""
import sqlite3
import time
from datetime import datetime

import requests

import config
from hash_chain import GENESIS_HASH, canonical_record_string, compute_hash

try:
    from w1thermsensor import W1ThermSensor
    HARDWARE_AVAILABLE = True
except ImportError:
    HARDWARE_AVAILABLE = False

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, unit_id TEXT NOT NULL, temp_c REAL NOT NULL, hash TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def get_last_hash(conn) -> str:
    row = conn.execute("SELECT hash FROM readings ORDER BY id DESC LIMIT 1").fetchone()
    return row[0] if row else GENESIS_HASH


def read_probe(sensor_id: str) -> float:
    if HARDWARE_AVAILABLE:
        sensor = W1ThermSensor(sensor_id=sensor_id)
        return sensor.get_temperature()
    # Dev/demo fallback without real hardware attached
    import random
    return round(random.uniform(-20, 5), 2)


def alert(unit_name: str, temp_c: float, safe_range: tuple):
    print(f"ALERT: {unit_name} out of range: {temp_c}C (safe range {safe_range})")
    if GPIO_AVAILABLE:
        GPIO.output(config.ALERT_BUZZER_PIN, GPIO.HIGH)
        GPIO.output(config.ALERT_LED_PIN, GPIO.HIGH)
        time.sleep(2)
        GPIO.output(config.ALERT_BUZZER_PIN, GPIO.LOW)
        GPIO.output(config.ALERT_LED_PIN, GPIO.LOW)
    if config.WEBHOOK_URL:
        try:
            requests.post(config.WEBHOOK_URL, json={
                "unit": unit_name, "temp_c": temp_c, "safe_range": safe_range,
            }, timeout=5)
        except requests.RequestException as e:
            print(f"Webhook post failed (non-fatal, compliance record unaffected): {e}")


def log_reading(conn, sensor_id: str, unit_name: str, temp_c: float):
    ts = datetime.now().isoformat()
    previous_hash = get_last_hash(conn)
    record_str = canonical_record_string(ts, sensor_id, temp_c)
    this_hash = compute_hash(previous_hash, record_str)

    conn.execute(
        "INSERT INTO readings (ts, unit_id, temp_c, hash) VALUES (?,?,?,?)",
        (ts, sensor_id, temp_c, this_hash),
    )
    conn.commit()
    print(f"[{unit_name}] {temp_c}C logged (hash {this_hash[:12]}...)")


def main():
    init_db()
    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(config.ALERT_BUZZER_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.ALERT_LED_PIN, GPIO.OUT, initial=GPIO.LOW)

    conn = sqlite3.connect(config.DB_PATH)
    print("Cold-chain logger running. Ctrl+C to stop.")
    try:
        while True:
            for sensor_id, info in config.UNITS.items():
                temp_c = read_probe(sensor_id)
                log_reading(conn, sensor_id, info["name"], temp_c)
                if not (info["min_c"] <= temp_c <= info["max_c"]):
                    alert(info["name"], temp_c, (info["min_c"], info["max_c"]))
            time.sleep(config.POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        conn.close()
        if GPIO_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
