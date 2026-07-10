#!/usr/bin/env python3
"""
Weather Station with Cloud Upload
-------------------------------------
Reads a DHT22 (temp/humidity) and BMP280 (pressure) sensor, logs
locally to CSV, and publishes each reading as JSON over MQTT so a
cloud/home dashboard can subscribe to it.

Wiring (BCM numbering):
    GPIO4        -> DHT22 DATA (10k pull-up to 3.3V)
    GPIO2 (SDA)  -> BMP280 SDA
    GPIO3 (SCL)  -> BMP280 SCL
"""
import csv
import json
import os
import time

import adafruit_dht
import board
import adafruit_bmp280
import paho.mqtt.client as mqtt

# --- Placeholders: fill in for your own broker/network ---
MQTT_BROKER = "your-mqtt-broker.local"  # e.g. a Mosquitto broker on your LAN
MQTT_PORT = 1883
MQTT_TOPIC = "home/weather-station"
MQTT_USERNAME = None  # set to a string if your broker requires auth
MQTT_PASSWORD = None  # never commit real credentials -- use env vars instead

READ_INTERVAL = 60  # seconds between readings
CSV_PATH = os.path.join(os.path.dirname(__file__), "weather_log.csv")

dht_sensor = adafruit_dht.DHT22(board.D4, use_pulseio=False)
i2c = board.I2C()
bmp_sensor = adafruit_bmp280.Adafruit_BMP280_I2C(i2c, address=0x76)
bmp_sensor.sea_level_pressure = 1013.25  # standard reference, adjust for your altitude


def ensure_csv_header():
    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(
                ["timestamp", "temperature_c", "humidity_pct", "pressure_hpa"]
            )


def read_readings():
    """Combine the DHT22 (temp+humidity) and BMP280 (pressure+temp)
    into a single reading, averaging the two temperature sources."""
    dht_temp, humidity, bmp_temp, pressure = None, None, None, None
    try:
        dht_temp = dht_sensor.temperature
        humidity = dht_sensor.humidity
    except RuntimeError as err:
        print(f"DHT22 read failed (will retry next cycle): {err}")

    bmp_temp = bmp_sensor.temperature
    pressure = bmp_sensor.pressure

    if dht_temp is not None:
        temperature = (dht_temp + bmp_temp) / 2
    else:
        temperature = bmp_temp

    return temperature, humidity, pressure


def build_mqtt_client():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        client.loop_start()
    except Exception as err:  # noqa: BLE001 - broker may be offline at boot
        print(f"MQTT connect failed (will keep logging locally): {err}")
    return client


def main():
    ensure_csv_header()
    mqtt_client = build_mqtt_client()
    print(f"Weather station running. Logging to {CSV_PATH} every {READ_INTERVAL}s.")

    try:
        while True:
            temperature, humidity, pressure = read_readings()
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

            with open(CSV_PATH, "a", newline="") as f:
                csv.writer(f).writerow(
                    [timestamp, round(temperature, 1),
                     round(humidity, 1) if humidity else "", round(pressure, 1)]
                )

            payload = json.dumps({
                "timestamp": timestamp,
                "temperature_c": round(temperature, 1),
                "humidity_pct": round(humidity, 1) if humidity else None,
                "pressure_hpa": round(pressure, 1),
            })

            try:
                mqtt_client.publish(MQTT_TOPIC, payload)
            except Exception as err:  # noqa: BLE001 - keep the station alive
                print(f"MQTT publish failed: {err}")

            print(f"{timestamp}  {payload}")
            time.sleep(READ_INTERVAL)
    except KeyboardInterrupt:
        print("\nWeather station stopped.")
    finally:
        dht_sensor.exit()
        mqtt_client.loop_stop()


if __name__ == "__main__":
    main()
