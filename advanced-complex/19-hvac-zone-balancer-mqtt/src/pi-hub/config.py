"""Shared configuration for the multi-zone HVAC balancer hub."""
import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "hvac_hub")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")

DB_PATH = "src/pi-hub/hvac.db"
DASHBOARD_PORT = 5000

ZONE_SETPOINTS_C = {
    "living_room": 21.5,
    "bedrooms": 20.0,
    "basement": 19.0,
    "office": 21.0,
}

PID_KP = 25.0
PID_KI = 0.3
PID_KD = 2.0

FURNACE_RELAY_PIN = 17
AC_RELAY_PIN = 27
BLOWER_RELAY_PIN = 22

MIN_EQUIPMENT_OFF_SECONDS = 300   # short-cycle protection
MIN_EQUIPMENT_ON_SECONDS = 180
DEMAND_THRESHOLD_PCT = 20.0        # zone PID output above this counts as "calling for" heat/cool
