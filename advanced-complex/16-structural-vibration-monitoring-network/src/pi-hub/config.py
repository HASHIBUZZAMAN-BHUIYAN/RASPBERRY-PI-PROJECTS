"""Shared configuration for the structural vibration monitoring hub."""
import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "vibration_hub")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")

DB_PATH = "src/pi-hub/vibration.db"
DASHBOARD_PORT = 5000

BASELINE_EMA_ALPHA = 0.05
DEVIATION_SIGMA = 4.0
MIN_CONSECUTIVE_READINGS = 3
MIN_READINGS_BEFORE_ALERTING = 50   # let the baseline settle before trusting deviations
