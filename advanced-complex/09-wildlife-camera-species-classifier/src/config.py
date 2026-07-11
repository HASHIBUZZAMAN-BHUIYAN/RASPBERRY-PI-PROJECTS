"""Shared configuration for the wildlife camera species classifier."""

DB_PATH = "src/sightings.db"
IMAGES_DIR = "src/sightings"

PIR_PIN = 4
IR_LED_PIN = 17
LDR_PIN = 27
STATUS_LED_PIN = 22

DARK_THRESHOLD_SECONDS = 0.5   # RC discharge time above this = "dark", enable IR LEDs

BURST_FRAME_COUNT = 6
BURST_INTERVAL_SECONDS = 0.15

MODEL_PATH = "src/models/species_classifier.tflite"
LABELS = ["deer", "fox", "raccoon", "coyote", "bird", "cat", "unidentified"]
INPUT_SIZE = (224, 224)
MIN_CONFIDENCE = 0.55

DASHBOARD_PORT = 5000
