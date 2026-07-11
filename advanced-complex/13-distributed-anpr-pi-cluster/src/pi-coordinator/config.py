"""Shared configuration for the ANPR coordinator Pi."""
import os
import re
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "src/pi-coordinator/anpr.db"
DASHBOARD_PORT = 5000

WORKER_TOKEN = os.getenv("WORKER_TOKEN", "dev-token-change-me")
ALLOW_LIST = set(os.getenv("ALLOW_LIST", "").split(","))

PLATE_REGEX = re.compile(r"^[A-Z]{2,3}[0-9]{3,4}$")  # adjust for your region's plate format

GATE_SERVO_PIN = 18
GRANTED_LED_PIN = 23
DENIED_LED_PIN = 24
GATE_OPEN_SECONDS = 5

MIN_CANDIDATE_AREA = 1500
CANDIDATE_ASPECT_RATIO_RANGE = (2.0, 5.5)   # width:height typical for plates
