"""
Home Automation Hub — Zigbee bridge (runs on its own Pi with a Zigbee dongle).

Translates Zigbee device events to MQTT state topics on the hub's broker.
For real Zigbee hardware, replace `poll_zigbee_devices()` with a proper
zigbee2mqtt/python-zigbee-herdsman-style integration — the MQTT topic
contract (`zigbee/<device_id>/state`) is what the hub's rules engine
expects and would stay identical.
"""
import json
import os
import time

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

HUB_MQTT_HOST = os.getenv("HUB_MQTT_HOST", "localhost")
HUB_MQTT_PORT = int(os.getenv("HUB_MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "zigbee_bridge")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")

POLL_INTERVAL_SECONDS = 2


def poll_zigbee_devices() -> dict:
    """
    Placeholder for real Zigbee dongle polling (e.g. via zigpy/bellows).
    Returns a dict of {device_id: state_dict} for any devices with new state.
    Swap this out for your dongle's actual API/library calls.
    """
    # Demo stub — in a real deployment this reads from the Zigbee coordinator
    # dongle's serial/USB interface via zigpy or a zigbee2mqtt subprocess.
    return {}


def main():
    client = mqtt.Client()
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.connect(HUB_MQTT_HOST, HUB_MQTT_PORT, keepalive=30)
    client.loop_start()

    print("Zigbee bridge running. Ctrl+C to stop.")
    try:
        while True:
            updates = poll_zigbee_devices()
            for device_id, state in updates.items():
                topic = f"zigbee/{device_id}/state"
                client.publish(topic, json.dumps(state))
                print(f"Published {topic}: {state}")
            time.sleep(POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        client.loop_stop()


if __name__ == "__main__":
    main()
