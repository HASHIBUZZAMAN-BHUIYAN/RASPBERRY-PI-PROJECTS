"""Shared configuration for the building occupancy analytics platform."""
import os
from dotenv import load_dotenv

load_dotenv()

CAMERA_ZONES = {
    "lobby": 0,
    "open_office": 1,
    "conference_a": 2,
    # "warehouse_floor": "rtsp://user:pass@192.168.1.55:554/stream1",
}

DETECTION_FPS = 3
MODEL_PATH = "src/models/mobilenet_ssd_person.tflite"
PERSON_CLASS_ID = 0          # adjust to match your model's label map
MIN_CONFIDENCE = 0.5
TRACK_MATCH_DISTANCE_PX = 80

WRITE_INTERVAL_SECONDS = 10

API_TOKEN = os.getenv("API_TOKEN", "dev-token-change-me")
API_PORT = 8000

INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "")
INFLUX_ORG = os.getenv("INFLUX_ORG", "facilities")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "occupancy")

DASHBOARD_PORT = 5000
