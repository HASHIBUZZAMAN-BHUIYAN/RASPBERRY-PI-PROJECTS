"""Shared configuration for the perimeter security mesh hub."""
import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "perimeter_hub")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")

DB_PATH = "src/pi-hub/perimeter.db"
SNAPSHOTS_DIR = "src/pi-hub/snapshots"
DASHBOARD_PORT = 5000

CORRELATION_WINDOW_SECONDS = 20
ALARM_DURATION_SECONDS = 15

STROBE_RELAY_PIN = 17
SIREN_RELAY_PIN = 27
