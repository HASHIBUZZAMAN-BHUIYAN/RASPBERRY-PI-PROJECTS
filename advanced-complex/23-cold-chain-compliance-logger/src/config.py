"""Shared configuration for the cold-chain compliance logger."""
import os
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "src/cold_chain.db"
POLL_INTERVAL_SECONDS = 60

# Map each DS18B20's factory sensor ID (discover via `w1thermsensor` on first
# boot) to a human-readable unit name and its safe temperature range (C).
UNITS = {
    "3b-000000111111": {"name": "walk_in_freezer", "min_c": -25.0, "max_c": -15.0},
    "3b-000000222222": {"name": "walk_in_fridge", "min_c": 1.0, "max_c": 4.0},
    "3b-000000333333": {"name": "vaccine_fridge", "min_c": 2.0, "max_c": 8.0},
}

ALERT_BUZZER_PIN = 17
ALERT_LED_PIN = 27
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")

API_TOKEN = os.getenv("API_TOKEN", "dev-token-change-me")
API_PORT = 8000
