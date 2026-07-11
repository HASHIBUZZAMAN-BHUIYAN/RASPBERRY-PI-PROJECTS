"""Shared configuration for the multi-room sensor mesh hub."""
import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "mesh_hub")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")

DB_PATH = "src/pi-hub/mesh.db"
DASHBOARD_PORT = 5000

NODE_TIMEOUT_SECONDS = 180
ALERT_CHECK_INTERVAL_SECONDS = 60

ROOM_TEMP_BOUNDS = {
    "garage": (2.0, 35.0),
    "basement": (5.0, 30.0),
    "default": (10.0, 32.0),
}
