"""Shared configuration for a relay-node Pi. Deploy this same script on each
relay node with a different .env (NODE_ID/ROOM/credentials)."""
import os
from dotenv import load_dotenv

load_dotenv()

HUB_MQTT_HOST = os.getenv("HUB_MQTT_HOST", "localhost")
HUB_MQTT_PORT = int(os.getenv("HUB_MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "relay_node")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")
NODE_ID = os.getenv("NODE_ID", "relay_node_1")
ROOM = os.getenv("ROOM", "hallway")

# Maps logical device names (used in MQTT topics) to this node's relay channels
CHANNEL_DEVICE_MAP = {
    "light": {"relay_pin": 5, "led_pin": 20},
    "fan": {"relay_pin": 6, "led_pin": 21},
    "outlet": {"relay_pin": 13, "led_pin": 22},
    "spare": {"relay_pin": 19, "led_pin": 23},
}
