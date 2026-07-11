"""Shared configuration for the CV quality-inspection line."""

DB_PATH = "src/line.db"
REJECTS_DIR = "src/rejects"

BREAK_BEAM_PIN = 4
SERVO_PIN = 18
PASS_LED_PIN = 23
REJECT_LED_PIN = 24
CONVEYOR_RELAY_PIN = 25

MODEL_PATH = "src/models/defect_classifier.tflite"
LABELS = ["good", "scratch", "dent", "discoloration", "misalignment"]
INPUT_SIZE = (224, 224)          # (width, height) expected by the TFLite model
MIN_CONFIDENCE = 0.60            # below this, treat as "review needed" and reject

REJECT_SERVO_ANGLE = 90
PASS_SERVO_ANGLE = 0
REJECT_SERVO_HOLD_SECONDS = 0.8

DASHBOARD_PORT = 5000
