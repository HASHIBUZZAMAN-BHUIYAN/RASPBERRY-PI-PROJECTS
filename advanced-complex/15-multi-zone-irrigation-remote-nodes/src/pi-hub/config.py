"""Shared configuration for the multi-zone irrigation controller hub."""
import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "irrigation_hub")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")

WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
WEATHER_LAT = os.getenv("WEATHER_LAT", "40.7128")
WEATHER_LON = os.getenv("WEATHER_LON", "-74.0060")
RAIN_PROBABILITY_SKIP_THRESHOLD = 0.5   # skip watering if forecast rain probability exceeds this

DB_PATH = "src/pi-hub/irrigation.db"
DASHBOARD_PORT = 5000

RAIN_SENSOR_PIN = 26

ZONE_RELAY_PINS = {
    "front_lawn": 5,
    "back_lawn": 6,
    "garden_beds": 13,
    "planters": 19,
}

# hour of day (24h) each zone starts its watering check, plus target moisture and duration
ZONE_SCHEDULE = {
    "front_lawn": {"hour": 6, "moisture_target_pct": 35, "duration_minutes": 15},
    "back_lawn": {"hour": 6, "moisture_target_pct": 35, "duration_minutes": 15},
    "garden_beds": {"hour": 7, "moisture_target_pct": 45, "duration_minutes": 10},
    "planters": {"hour": 7, "moisture_target_pct": 50, "duration_minutes": 5},
}
