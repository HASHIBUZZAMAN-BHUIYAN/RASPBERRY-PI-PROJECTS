"""Shared configuration for the home automation hub Pi."""
import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "hub")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")

DB_PATH = "src/pi-hub/home.db"
DASHBOARD_PORT = 5000

# Approximate location for sunset-based rules (replace with your own)
LATITUDE = 40.7128
LONGITUDE = -74.0060
