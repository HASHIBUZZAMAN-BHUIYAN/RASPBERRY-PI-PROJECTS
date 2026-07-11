"""
Home Automation Hub — relay node (runs on each relay-node Pi).

Deliberately dumb: subscribes to this room's command topics, drives the
matching GPIO relay, and publishes a status confirmation. No automation
logic lives here — that's the hub's job.
"""
import json

import paho.mqtt.client as mqtt

import config

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False


def setup_gpio():
    if not GPIO_AVAILABLE:
        return
    GPIO.setmode(GPIO.BCM)
    for device in config.CHANNEL_DEVICE_MAP.values():
        GPIO.setup(device["relay_pin"], GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(device["led_pin"], GPIO.OUT, initial=GPIO.LOW)


def set_device(device_name: str, on: bool):
    device = config.CHANNEL_DEVICE_MAP.get(device_name)
    if not device:
        print(f"Unknown device '{device_name}' for this node, ignoring.")
        return False
    if GPIO_AVAILABLE:
        GPIO.output(device["relay_pin"], GPIO.HIGH if on else GPIO.LOW)
        GPIO.output(device["led_pin"], GPIO.HIGH if on else GPIO.LOW)
    return True


def on_connect(client, userdata, flags, rc):
    print(f"[{config.NODE_ID}] connected to hub broker (rc={rc})")
    client.subscribe(f"home/{config.ROOM}/+/set")


def on_message(client, userdata, msg):
    parts = msg.topic.split("/")
    if len(parts) != 4:
        return
    _, room, device_name, _ = parts
    if room != config.ROOM:
        return

    try:
        payload = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        return

    desired_on = payload.get("state") == "on"
    if set_device(device_name, desired_on):
        status_topic = f"home/{room}/{device_name}/status"
        client.publish(status_topic, json.dumps({"state": "on" if desired_on else "off"}))
        print(f"[{config.NODE_ID}] {device_name} -> {'on' if desired_on else 'off'}")


def main():
    setup_gpio()
    client = mqtt.Client(client_id=config.NODE_ID)
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(config.HUB_MQTT_HOST, config.HUB_MQTT_PORT, keepalive=30)
    print(f"Relay node '{config.NODE_ID}' running for room '{config.ROOM}'. Ctrl+C to stop.")
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        if GPIO_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
