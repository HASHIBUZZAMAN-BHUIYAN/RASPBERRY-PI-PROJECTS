"""Shared configuration for the predictive maintenance monitor."""
import os
from dotenv import load_dotenv

load_dotenv()

INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "")
INFLUX_ORG = os.getenv("INFLUX_ORG", "plant")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "predictive_maintenance")

TICKET_WEBHOOK_URL = os.getenv("TICKET_WEBHOOK_URL", "")
API_TOKEN = os.getenv("API_TOKEN", "dev-token-change-me")
API_PORT = 5000

SAMPLE_WINDOW_SECONDS = 2.0
ACCEL_SAMPLE_RATE_HZ = 400
SAMPLE_INTERVAL_SECONDS = 10

CT_RATIO = 100.0 / 0.05      # SCT-013-000 example: 100A:50mA
BURDEN_OHMS = 22.0

MODEL_PATH = "src/models/isolation_forest.joblib"
TRAINING_LOOKBACK_DAYS = 7
ANOMALY_SCORE_THRESHOLD = 40.0     # health score (0-100); below this is "anomalous"
MIN_CONSECUTIVE_ANOMALOUS_WINDOWS = 6
