#!/usr/bin/env python3
"""
DHT22 Temperature & Humidity Logger
-------------------------------------
Polls a DHT22 sensor every LOG_INTERVAL seconds and appends readings
to a CSV file.

Wiring (BCM numbering):
    GPIO4 -> DHT22 DATA pin (with 10k pull-up resistor to 3.3V)
"""
import csv
import os
import time

import adafruit_dht
import board

DATA_PIN = board.D4
LOG_INTERVAL = 60  # seconds between readings
CSV_PATH = os.path.join(os.path.dirname(__file__), "readings.csv")
MAX_RETRIES = 2  # DHT reads occasionally fail the checksum; retry briefly


def ensure_csv_header():
    """Create the CSV with a header row if it doesn't exist yet."""
    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(["timestamp", "temperature_c", "humidity_pct"])


def read_sensor(sensor):
    """Attempt a sensor read with retries, since the DHT protocol
    occasionally times out or fails its checksum on a busy Pi."""
    for attempt in range(MAX_RETRIES + 1):
        try:
            temperature_c = sensor.temperature
            humidity = sensor.humidity
            if temperature_c is not None and humidity is not None:
                return temperature_c, humidity
        except RuntimeError as err:
            # Expected occasionally -- DHT sensors are timing-sensitive.
            print(f"Read attempt {attempt + 1} failed: {err}")
            time.sleep(2)
    return None, None


def main():
    sensor = adafruit_dht.DHT22(DATA_PIN, use_pulseio=False)
    ensure_csv_header()
    print(f"Logging DHT22 readings every {LOG_INTERVAL}s to {CSV_PATH}")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            temperature_c, humidity = read_sensor(sensor)
            if temperature_c is not None:
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                row = [timestamp, round(temperature_c, 1), round(humidity, 1)]
                with open(CSV_PATH, "a", newline="") as f:
                    csv.writer(f).writerow(row)
                print(f"{timestamp}  Temp: {temperature_c:.1f}C  Humidity: {humidity:.1f}%")
            else:
                print("Failed to get a valid reading this cycle, skipping.")
            time.sleep(LOG_INTERVAL)
    except KeyboardInterrupt:
        print("\nLogging stopped.")
    finally:
        sensor.exit()


if __name__ == "__main__":
    main()
