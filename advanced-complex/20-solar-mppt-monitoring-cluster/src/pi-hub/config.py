"""Shared configuration for the solar MPPT monitoring cluster hub."""
import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "solar_hub")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")

INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "")
INFLUX_ORG = os.getenv("INFLUX_ORG", "home")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "solar")

DASHBOARD_PORT = 5000

BASELINE_EMA_ALPHA = 0.1
LOW_EFFICIENCY_RATIO = 0.6   # flag if a string's power is under 60% of its own hour-of-day baseline
FLEET_DIP_TOLERANCE = 0.25   # if the whole fleet dipped by more than this fraction, assume weather, not a fault
