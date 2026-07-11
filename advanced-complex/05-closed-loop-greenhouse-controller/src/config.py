"""Shared configuration for the closed-loop greenhouse controller."""
import os
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "src/greenhouse.db"
CONTROL_INTERVAL_SECONDS = 10

DHT_PINS = {"zone1": 4, "zone2": 17, "zone3": 27}
SOIL_ADC_CHANNELS = {"zone1": 0, "zone2": 1, "zone3": 2}

RELAY_PINS = {"heater": 5, "fan": 6, "humidifier": 13, "grow_lights": 19}
STATUS_LED_PINS = {"heater": 20, "fan": 21, "humidifier": 22, "grow_lights": 23}

DEFAULT_SETPOINTS = {
    "temperature_c": 24.0,
    "humidity_pct": 65.0,
    "soil_moisture_min_pct": 30.0,
}

PID_KP = 40.0
PID_KI = 0.5
PID_KD = 5.0

GROW_LIGHT_HOURS = (6, 20)   # on between 06:00-20:00 if ambient light is low
LOW_LIGHT_LUX_THRESHOLD = 200

API_TOKEN = os.getenv("API_TOKEN", "dev-token-change-me")
API_PORT = 5000
