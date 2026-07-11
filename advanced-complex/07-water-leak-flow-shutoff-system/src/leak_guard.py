"""
Water Leak & Flow Monitoring System — core closed-loop safety controller.

Runs continuously and independently of any dashboard/API: interrupt-driven
flow counting, moisture polling, and pressure sampling feed a priority-order
decision loop that can close a motorized shutoff valve without any network
dependency (Telegram alerts are best-effort, not required for the safety
action itself).
"""
import os
import sqlite3
import threading
import time
from datetime import datetime

import requests

import config

REOPEN_SIGNAL_PATH = "src/reopen_requested.flag"

try:
    import RPi.GPIO as GPIO
    import busio
    import digitalio
    import board
    from adafruit_mcp3xxx.mcp3008 import MCP3008
    from adafruit_mcp3xxx.analog_in import AnalogIn
    HARDWARE_AVAILABLE = True
except (ImportError, RuntimeError, NotImplementedError):
    HARDWARE_AVAILABLE = False

pulse_count = 0
pulse_lock = threading.Lock()
valve_closed = False
flow_start_time = None


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, flow_lpm REAL, pressure_psi REAL, valve_closed INTEGER
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, reason TEXT NOT NULL, action TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def on_flow_pulse(channel):
    global pulse_count
    with pulse_lock:
        pulse_count += 1


def close_valve(reason: str):
    global valve_closed
    if valve_closed:
        return
    valve_closed = True
    if HARDWARE_AVAILABLE:
        GPIO.output(config.VALVE_RELAY_PIN, GPIO.HIGH)
        GPIO.output(config.BUZZER_PIN, GPIO.HIGH)
        GPIO.output(config.STATUS_LED_PIN, GPIO.HIGH)
    log_event(reason, "valve_closed")
    send_telegram_alert(f"WATER SHUTOFF triggered: {reason}. Valve closed.")
    print(f"!!! VALVE CLOSED: {reason} !!!")


def reopen_valve(source: str = "manual"):
    global valve_closed, flow_start_time
    valve_closed = False
    flow_start_time = None
    if HARDWARE_AVAILABLE:
        GPIO.output(config.VALVE_RELAY_PIN, GPIO.LOW)
        GPIO.output(config.BUZZER_PIN, GPIO.LOW)
        GPIO.output(config.STATUS_LED_PIN, GPIO.LOW)
    log_event(f"reopened_by_{source}", "valve_opened")
    print(f"Valve reopened ({source}).")


def log_event(reason: str, action: str):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO events (ts, reason, action) VALUES (?, ?, ?)",
        (datetime.now().isoformat(), reason, action),
    )
    conn.commit()
    conn.close()


def send_telegram_alert(message: str):
    if not config.TELEGRAM_BOT_TOKEN:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": config.TELEGRAM_CHAT_ID, "text": message},
            timeout=5,
        )
    except requests.RequestException as e:
        print(f"Telegram alert failed (non-fatal): {e}")


def on_reopen_button(channel):
    reopen_valve(source="button")


def read_moisture_probes() -> list:
    if not HARDWARE_AVAILABLE:
        return []
    wet = []
    for name, pin in config.MOISTURE_PINS.items():
        if GPIO.input(pin) == GPIO.LOW:  # LOW = wet (comparator board pulls low)
            wet.append(name)
    return wet


def main():
    global flow_start_time
    init_db()

    if HARDWARE_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(config.FLOW_PULSE_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.add_event_detect(config.FLOW_PULSE_PIN, GPIO.RISING, callback=on_flow_pulse)

        for pin in config.MOISTURE_PINS.values():
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

        GPIO.setup(config.VALVE_RELAY_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.BUZZER_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.STATUS_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.REOPEN_BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.add_event_detect(
            config.REOPEN_BUTTON_PIN, GPIO.FALLING,
            callback=on_reopen_button, bouncetime=1000,
        )

        spi = busio.SPI(clock=board.SCK, MISO=board.MISO, MOSI=board.MOSI)
        cs = digitalio.DigitalInOut(board.CE0)
        mcp = MCP3008(spi, cs)
        pressure_channel = AnalogIn(mcp, 0)

    print("Leak guard running. Ctrl+C to stop.")
    global pulse_count
    try:
        while True:
            with pulse_lock:
                pulses, pulse_count = pulse_count, 0
            flow_lpm = (pulses / config.FLOW_PULSES_PER_LITER) * 60

            pressure_psi = 0.0
            if HARDWARE_AVAILABLE:
                pressure_psi = round((pressure_channel.voltage / 3.3) * 100, 1)

            wet_probes = read_moisture_probes()

            # Rule 1: moisture detected anywhere
            if wet_probes:
                close_valve(f"moisture_detected:{','.join(wet_probes)}")

            # Rule 2: sustained continuous flow
            if flow_lpm > 0.1:
                if flow_start_time is None:
                    flow_start_time = time.time()
                elif (time.time() - flow_start_time) / 60 > config.MAX_CONTINUOUS_FLOW_MINUTES:
                    close_valve("sustained_flow_timeout")
            else:
                flow_start_time = None

            # Rule 3: pressure anomaly (log only, does not auto-close)
            if not valve_closed and flow_lpm < 0.1 and pressure_psi < config.LOW_PRESSURE_PSI_THRESHOLD:
                log_event("possible_upstream_failure", "warning_logged")

            conn = sqlite3.connect(config.DB_PATH)
            conn.execute(
                "INSERT INTO readings (ts, flow_lpm, pressure_psi, valve_closed) VALUES (?,?,?,?)",
                (datetime.now().isoformat(), round(flow_lpm, 2), pressure_psi, int(valve_closed)),
            )
            conn.commit()
            conn.close()

            print(f"Flow={flow_lpm:.2f} L/min Pressure={pressure_psi:.1f} psi Valve closed={valve_closed}")

            # Pick up remote re-open requests from api_server.py (best-effort, polled)
            if valve_closed and os.path.exists(REOPEN_SIGNAL_PATH):
                os.remove(REOPEN_SIGNAL_PATH)
                reopen_valve(source="remote_api")

            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        if HARDWARE_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
