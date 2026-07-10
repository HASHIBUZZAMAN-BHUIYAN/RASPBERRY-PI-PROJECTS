#!/usr/bin/env python3
"""
LoRa Long-Range Sensor Mesh Gateway
----------------------------------------
Listens continuously for LoRa packets from remote battery-powered
sensor nodes, blinks a status LED per received packet, logs to CSV,
and republishes each reading to MQTT keyed by node ID.

Wiring (BCM numbering):
    GPIO10/9/11/8/25 -> RFM95 MOSI/MISO/SCK/CS/RST
    GPIO17            -> Status LED (blinks on each received packet)

Expected packet payload format from each remote node (plain ASCII CSV):
    "<node_id>,<temperature_c>,<battery_v>"
"""
import csv
import json
import os
import time

import board
import busio
import digitalio
import adafruit_rfm9x
import paho.mqtt.client as mqtt
from gpiozero import LED

LORA_FREQUENCY_MHZ = 915.0  # use 868.0 in most of Europe -- check your region's ISM band rules
RFM95_CS_PIN = board.CE0
RFM95_RESET_PIN = board.D25

STATUS_LED_PIN = 17

MQTT_BROKER = "your-mqtt-broker.local"
MQTT_PORT = 1883
MQTT_TOPIC_PREFIX = "sensors/lora"

CSV_PATH = os.path.join(os.path.dirname(__file__), "lora_gateway_log.csv")

status_led = LED(STATUS_LED_PIN)


def ensure_csv_header():
    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(
                ["timestamp", "node_id", "temperature_c", "battery_v", "rssi"]
            )


def build_radio():
    spi = busio.SPI(clock=board.SCK, MOSI=board.MOSI, MISO=board.MISO)
    cs = digitalio.DigitalInOut(RFM95_CS_PIN)
    reset = digitalio.DigitalInOut(RFM95_RESET_PIN)
    radio = adafruit_rfm9x.RFM9x(spi, cs, reset, LORA_FREQUENCY_MHZ)
    radio.tx_power = 13  # dBm; keep modest for shorter test ranges/regulatory limits
    return radio


def build_mqtt_client():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        client.loop_start()
    except Exception as err:  # noqa: BLE001 - gateway should keep logging even if MQTT is down
        print(f"MQTT connect failed (will keep logging locally): {err}")
    return client


def parse_payload(raw_bytes):
    try:
        text = raw_bytes.decode("ascii").strip()
        node_id, temperature_c, battery_v = text.split(",")
        return node_id, float(temperature_c), float(battery_v)
    except (UnicodeDecodeError, ValueError):
        return None


def main():
    ensure_csv_header()
    radio = build_radio()
    mqtt_client = build_mqtt_client()

    print(f"LoRa gateway listening at {LORA_FREQUENCY_MHZ} MHz. Ctrl+C to exit.")
    try:
        while True:
            packet = radio.receive(timeout=5.0)
            if packet is None:
                continue  # no packet this cycle, keep listening

            status_led.on()
            parsed = parse_payload(packet)
            rssi = radio.last_rssi

            if parsed is None:
                print(f"Received unparseable packet (RSSI {rssi}): {packet!r}")
                status_led.off()
                continue

            node_id, temperature_c, battery_v = parsed
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            print(f"{timestamp}  node={node_id}  temp={temperature_c}C  "
                  f"batt={battery_v}V  rssi={rssi}")

            with open(CSV_PATH, "a", newline="") as f:
                csv.writer(f).writerow(
                    [timestamp, node_id, temperature_c, battery_v, rssi]
                )

            payload = json.dumps({
                "timestamp": timestamp,
                "temperature_c": temperature_c,
                "battery_v": battery_v,
                "rssi": rssi,
            })
            try:
                mqtt_client.publish(f"{MQTT_TOPIC_PREFIX}/{node_id}", payload)
            except Exception as err:  # noqa: BLE001
                print(f"MQTT publish failed: {err}")

            status_led.off()
    except KeyboardInterrupt:
        pass
    finally:
        status_led.off()
        mqtt_client.loop_stop()
        print("\nLoRa gateway stopped.")


if __name__ == "__main__":
    main()
