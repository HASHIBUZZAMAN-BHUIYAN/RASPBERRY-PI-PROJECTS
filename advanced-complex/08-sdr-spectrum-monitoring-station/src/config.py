"""Shared configuration for the SDR spectrum monitoring station."""

DB_PATH = "src/detections.db"
WATERFALL_PNG_PATH = "src/waterfall_latest.png"

# RTL-SDR hops across these (center_hz, span_hz) bands on a rotating basis
SCAN_BANDS = [
    (433_000_000, 2_000_000),   # 433 MHz ISM
    (868_000_000, 2_000_000),   # 868 MHz ISM
    (144_000_000, 2_000_000),   # 2m ham band
]
SECONDS_PER_BAND = 10

SAMPLE_RATE_HZ = 2_048_000
SAMPLES_PER_BLOCK = 8192
WATERFALL_ROWS = 200

NOISE_FLOOR_EMA_ALPHA = 0.02
DETECTION_THRESHOLD_DB = 12.0
MIN_CONSECUTIVE_BLOCKS = 2

ACTIVITY_LED_PIN = 17

DASHBOARD_PORT = 5000
