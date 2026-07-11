"""Shared configuration for the facial-recognition access control station."""
import os
from dotenv import load_dotenv

load_dotenv()

USERS_DB_PATH = "src/enrolled_users.db"
ACCESS_LOG_DB_PATH = "src/access_log.db"
SNAPSHOTS_DIR = "src/snapshots"

DOOR_RELAY_PIN = 18
GRANTED_LED_PIN = 23
DENIED_LED_PIN = 24
BUZZER_PIN = 25
EXIT_BUTTON_PIN = 4

MATCH_THRESHOLD = 0.55       # face_recognition distance; lower = stricter match
DOOR_OPEN_SECONDS = 4
SCAN_INTERVAL_SECONDS = 0.4

DB_ENCRYPTION_KEY = os.getenv("DB_ENCRYPTION_KEY", "dev-key-change-me")
API_TOKEN = os.getenv("API_TOKEN", "dev-token-change-me")
API_PORT = 5000
