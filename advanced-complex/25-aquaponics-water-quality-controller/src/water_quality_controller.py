"""
Aquaponics Water Quality Controller — closed-loop dosing/aeration engine.

Polls pH, dissolved-oxygen, TDS, and temperature sensors, applies
rate-limited/cooldown-gated pH dosing and simple DO-threshold aeration,
logs everything to SQLite, and fires a webhook if readings stay out of
bounds despite active correction.
"""
import sqlite3
import time
from datetime import datetime

import requests

import config

try:
    import board
    import busio
    import adafruit_ads1x15.ads1115 as ADS
    from adafruit_ads1x15.analog_in import AnalogIn
    from w1thermsensor import W1ThermSensor
    import RPi.GPIO as GPIO
    HARDWARE_AVAILABLE = True
except (ImportError, NotImplementedError, RuntimeError):
    HARDWARE_AVAILABLE = False

last_dose_time = {"ph_up": 0.0, "ph_down": 0.0}
out_of_bounds_cycles = {"ph": 0, "do": 0}


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, ph REAL, do_mgl REAL, tds_ppm REAL, temp_c REAL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, action TEXT NOT NULL, reason TEXT
        )
    """)
    conn.commit()
    conn.close()


def log_action(action: str, reason: str):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("INSERT INTO actions (ts, action, reason) VALUES (?,?,?)",
                 (datetime.now().isoformat(), action, reason))
    conn.commit()
    conn.close()
    print(f"ACTION: {action} — {reason}")


def voltage_to_ph(voltage: float) -> float:
    (v1, ph1), (v2, ph2) = config.PH_CALIBRATION
    slope = (ph2 - ph1) / (v2 - v1)
    return ph1 + slope * (voltage - v1)


def voltage_to_do_mgl(voltage: float) -> float:
    # Simple linear approximation against the saturated-water reference voltage
    return max(0.0, (voltage / config.DO_CALIBRATION_SATURATED_VOLTAGE) * 8.0)


def read_sensors(ph_channel, do_channel, tds_channel, temp_sensor) -> dict:
    if HARDWARE_AVAILABLE:
        return {
            "ph": round(voltage_to_ph(ph_channel.voltage), 2),
            "do_mgl": round(voltage_to_do_mgl(do_channel.voltage), 2),
            "tds_ppm": round(tds_channel.voltage * 500, 0),
            "temp_c": round(temp_sensor.get_temperature(), 1),
        }
    import random
    return {
        "ph": round(random.uniform(6.5, 7.5), 2),
        "do_mgl": round(random.uniform(4.5, 8.0), 2),
        "tds_ppm": round(random.uniform(200, 400), 0),
        "temp_c": round(random.uniform(20, 26), 1),
    }


def pulse_pump(pin: int, pump_name: str):
    if HARDWARE_AVAILABLE:
        GPIO.output(pin, GPIO.HIGH)
        time.sleep(config.DOSE_PULSE_SECONDS)
        GPIO.output(pin, GPIO.LOW)
    last_dose_time[pump_name] = time.time()


def maybe_dose_ph(ph: float):
    now = time.time()

    if ph < config.PH_MIN and (now - last_dose_time["ph_up"]) > config.DOSE_COOLDOWN_SECONDS:
        pulse_pump(config.PH_UP_PUMP_PIN, "ph_up")
        log_action("dose_ph_up", f"pH {ph} below minimum {config.PH_MIN}")
    elif ph > config.PH_MAX and (now - last_dose_time["ph_down"]) > config.DOSE_COOLDOWN_SECONDS:
        pulse_pump(config.PH_DOWN_PUMP_PIN, "ph_down")
        log_action("dose_ph_down", f"pH {ph} above maximum {config.PH_MAX}")
    elif ph < config.PH_MIN or ph > config.PH_MAX:
        log_action("no_dose_in_cooldown", f"pH {ph} out of range but dosing pump still in cooldown")


def maybe_aerate(do_mgl: float):
    if HARDWARE_AVAILABLE:
        GPIO.output(config.AERATOR_RELAY_PIN, GPIO.HIGH if do_mgl < config.DO_MIN_MGL else GPIO.LOW)
    if do_mgl < config.DO_MIN_MGL:
        log_action("aerator_on", f"DO {do_mgl}mg/L below minimum {config.DO_MIN_MGL}")


def check_sustained_alert(ph: float, do_mgl: float):
    ph_ok = config.PH_MIN <= ph <= config.PH_MAX
    do_ok = do_mgl >= config.DO_MIN_MGL

    out_of_bounds_cycles["ph"] = 0 if ph_ok else out_of_bounds_cycles["ph"] + 1
    out_of_bounds_cycles["do"] = 0 if do_ok else out_of_bounds_cycles["do"] + 1

    if out_of_bounds_cycles["ph"] >= config.SUSTAINED_ALERT_CYCLES:
        fire_alert("ph_sustained_out_of_bounds", ph)
        out_of_bounds_cycles["ph"] = 0
    if out_of_bounds_cycles["do"] >= config.SUSTAINED_ALERT_CYCLES:
        fire_alert("do_sustained_out_of_bounds", do_mgl)
        out_of_bounds_cycles["do"] = 0

    if HARDWARE_AVAILABLE:
        alerting = not ph_ok or not do_ok
        GPIO.output(config.ALERT_LED_PIN, GPIO.HIGH if alerting else GPIO.LOW)


def fire_alert(reason: str, value: float):
    log_action("alert_fired", f"{reason}: {value}")
    if HARDWARE_AVAILABLE:
        GPIO.output(config.ALERT_BUZZER_PIN, GPIO.HIGH)
        time.sleep(1)
        GPIO.output(config.ALERT_BUZZER_PIN, GPIO.LOW)
    if config.ALERT_WEBHOOK_URL:
        try:
            requests.post(config.ALERT_WEBHOOK_URL, json={"reason": reason, "value": value}, timeout=5)
        except requests.RequestException as e:
            print(f"Alert webhook failed (non-fatal): {e}")


def main():
    init_db()
    if HARDWARE_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        for pin in (config.PH_UP_PUMP_PIN, config.PH_DOWN_PUMP_PIN, config.AERATOR_RELAY_PIN,
                    config.ALERT_LED_PIN, config.ALERT_BUZZER_PIN):
            GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)

        i2c = busio.I2C(board.SCL, board.SDA)
        ads = ADS.ADS1115(i2c)
        ph_channel = AnalogIn(ads, ADS.P0)
        do_channel = AnalogIn(ads, ADS.P1)
        tds_channel = AnalogIn(ads, ADS.P2)
        temp_sensor = W1ThermSensor()
    else:
        ph_channel = do_channel = tds_channel = temp_sensor = None
        print("Hardware libraries unavailable — running with simulated data.")

    print("Water quality controller running. Ctrl+C to stop.")
    try:
        while True:
            readings = read_sensors(ph_channel, do_channel, tds_channel, temp_sensor)

            conn = sqlite3.connect(config.DB_PATH)
            conn.execute(
                "INSERT INTO readings (ts, ph, do_mgl, tds_ppm, temp_c) VALUES (?,?,?,?,?)",
                (datetime.now().isoformat(), readings["ph"], readings["do_mgl"],
                 readings["tds_ppm"], readings["temp_c"]),
            )
            conn.commit()
            conn.close()

            maybe_dose_ph(readings["ph"])
            maybe_aerate(readings["do_mgl"])
            check_sustained_alert(readings["ph"], readings["do_mgl"])

            print(f"pH={readings['ph']} DO={readings['do_mgl']}mg/L TDS={readings['tds_ppm']}ppm "
                  f"Temp={readings['temp_c']}C")
            time.sleep(config.POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        if HARDWARE_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
