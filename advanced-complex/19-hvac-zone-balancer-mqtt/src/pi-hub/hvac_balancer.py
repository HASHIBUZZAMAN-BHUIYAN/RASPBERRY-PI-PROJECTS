"""
Multi-Zone HVAC Balancer — hub balancing controller.

Runs one PID loop per zone (temperature -> damper duty-cycle), aggregates
zone demand to decide whether central equipment should run, and enforces
short-cycle protection on the furnace/AC/blower relays.
"""
import json
import sqlite3
import threading
import time
from datetime import datetime

import paho.mqtt.client as mqtt

import config
from pid import PID

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

zone_pids = {zone: PID(config.PID_KP, config.PID_KI, config.PID_KD) for zone in config.ZONE_SETPOINTS_C}
zone_demand = {zone: 0.0 for zone in config.ZONE_SETPOINTS_C}
demand_lock = threading.Lock()

equipment_state = {"running": False, "last_change": time.time()}
client = None


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS zone_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, zone TEXT NOT NULL, temp_c REAL NOT NULL, damper_duty REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS equipment_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, action TEXT NOT NULL, reason TEXT
        )
    """)
    conn.commit()
    conn.close()


def log_zone_reading(zone, temp_c, damper_duty):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO zone_readings (ts, zone, temp_c, damper_duty) VALUES (?,?,?,?)",
        (datetime.now().isoformat(), zone, temp_c, damper_duty),
    )
    conn.commit()
    conn.close()


def log_equipment(action, reason):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO equipment_log (ts, action, reason) VALUES (?,?,?)",
        (datetime.now().isoformat(), action, reason),
    )
    conn.commit()
    conn.close()


def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker (rc={rc})")
    client.subscribe("hvac/+/temp")


def on_message(client, userdata, msg):
    zone = msg.topic.split("/")[1]
    if zone not in config.ZONE_SETPOINTS_C:
        return
    try:
        payload = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        return

    temp_c = payload.get("temp_c")
    if temp_c is None:
        return

    setpoint = config.ZONE_SETPOINTS_C[zone]
    duty = zone_pids[zone].update(setpoint, temp_c)

    with demand_lock:
        zone_demand[zone] = duty

    client.publish(f"hvac/{zone}/damper_duty", json.dumps({"duty_pct": duty}), retain=True)
    log_zone_reading(zone, temp_c, duty)
    print(f"[{zone}] temp={temp_c}C setpoint={setpoint}C damper_duty={duty:.0f}%")


def equipment_aggregator_loop():
    global client
    while True:
        with demand_lock:
            any_demand = any(d > config.DEMAND_THRESHOLD_PCT for d in zone_demand.values())

        now = time.time()
        since_change = now - equipment_state["last_change"]

        if any_demand and not equipment_state["running"] and since_change > config.MIN_EQUIPMENT_OFF_SECONDS:
            set_equipment(True, "zone(s) calling for heat/cool")
        elif not any_demand and equipment_state["running"] and since_change > config.MIN_EQUIPMENT_ON_SECONDS:
            set_equipment(False, "all zones satisfied")

        time.sleep(30)


def set_equipment(running: bool, reason: str):
    equipment_state["running"] = running
    equipment_state["last_change"] = time.time()
    if GPIO_AVAILABLE:
        GPIO.output(config.BLOWER_RELAY_PIN, GPIO.HIGH if running else GPIO.LOW)
        GPIO.output(config.FURNACE_RELAY_PIN, GPIO.HIGH if running else GPIO.LOW)
    log_equipment("on" if running else "off", reason)
    print(f"Equipment {'ON' if running else 'OFF'}: {reason}")


def main():
    global client
    init_db()
    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        for pin in (config.FURNACE_RELAY_PIN, config.AC_RELAY_PIN, config.BLOWER_RELAY_PIN):
            GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)

    threading.Thread(target=equipment_aggregator_loop, daemon=True).start()

    client = mqtt.Client()
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=30)

    print("HVAC balancer running. Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
