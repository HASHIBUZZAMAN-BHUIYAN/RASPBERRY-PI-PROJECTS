"""
Distributed Sensor Hub — Arduino serial-to-REST bridge.

The Arduino Uno has no native networking, so it writes simple CSV lines
over USB-serial: "node_id,sensor_type,value,unit". This script reads that
stream continuously and forwards each line into the same REST API the
ESP32 node posts to directly, authenticating as the Arduino node.
Runs as its own always-on process, independent of the API's own lifecycle.
"""
import time

import requests
import serial

import config

HUB_URL = f"http://{config.HUB_API_HOST}:{config.HUB_API_PORT}/api/v1/readings"
HEADERS = {"Authorization": f"Bearer {config.ARDUINO_NODE_TOKEN}"}


def parse_line(line: str) -> dict:
    parts = line.strip().split(",")
    if len(parts) != 4:
        raise ValueError(f"expected 4 comma-separated fields, got: {line!r}")
    node_id, sensor_type, value, unit = parts
    return {"node_id": node_id, "sensor_type": sensor_type, "value": float(value), "unit": unit}


def forward_reading(reading: dict):
    try:
        resp = requests.post(HUB_URL, json=reading, headers=HEADERS, timeout=5)
        resp.raise_for_status()
        print(f"Forwarded: {reading}")
    except requests.RequestException as e:
        print(f"Failed to forward reading (will retry on next line): {e}")


def main():
    print(f"Serial bridge: opening {config.ARDUINO_SERIAL_PORT} @ {config.ARDUINO_SERIAL_BAUD} baud")
    while True:
        try:
            with serial.Serial(config.ARDUINO_SERIAL_PORT, config.ARDUINO_SERIAL_BAUD, timeout=5) as ser:
                print("Serial bridge running. Ctrl+C to stop.")
                while True:
                    raw = ser.readline().decode(errors="ignore")
                    if not raw:
                        continue
                    try:
                        reading = parse_line(raw)
                    except ValueError as e:
                        print(f"Skipping malformed line: {e}")
                        continue
                    forward_reading(reading)
        except serial.SerialException as e:
            print(f"Serial port error ({e}); retrying in 5s...")
            time.sleep(5)
        except KeyboardInterrupt:
            print("Stopped.")
            break


if __name__ == "__main__":
    main()
