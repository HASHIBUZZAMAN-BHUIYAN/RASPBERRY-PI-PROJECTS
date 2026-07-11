"""Shared configuration for the water leak & flow monitoring system."""
import os
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "src/leak.db"

FLOW_PULSE_PIN = 4
FLOW_PULSES_PER_LITER = 450       # YF-S201 approx calibration constant

MOISTURE_PINS = {
    "kitchen_sink": 17,
    "water_heater": 27,
    "basement_floor": 22,
    "washing_machine": 23,
}

VALVE_RELAY_PIN = 24
BUZZER_PIN = 25
STATUS_LED_PIN = 5
REOPEN_BUTTON_PIN = 6

MAX_CONTINUOUS_FLOW_MINUTES = 20
LOW_PRESSURE_PSI_THRESHOLD = 2.0

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
API_TOKEN = os.getenv("API_TOKEN", "dev-token-change-me")
API_PORT = 5001
