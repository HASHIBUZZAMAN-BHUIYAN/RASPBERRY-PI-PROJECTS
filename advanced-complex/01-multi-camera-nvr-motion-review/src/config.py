"""Shared configuration for the multi-camera NVR."""

# Camera sources: USB device index (int) or RTSP URL (str)
CAMERA_SOURCES = {
    "cam1": 0,
    "cam2": 1,
    "cam3": 2,
    "cam4": 3,
    # "cam1": "rtsp://user:pass@192.168.1.50:554/stream1",
}

# GPIO (BCM) status LED per camera
CAMERA_LED_PINS = {
    "cam1": 17,
    "cam2": 27,
    "cam3": 22,
    "cam4": 23,
}

STORAGE_DIR = "/mnt/nvr"
DB_PATH = "/mnt/nvr/nvr_events.db"

FRAME_WIDTH = 640
FRAME_HEIGHT = 480
TARGET_FPS = 15

PRE_ROLL_SECONDS = 3
COOLDOWN_SECONDS = 5
MOTION_MIN_AREA = 900          # ignore contours smaller than this (pixels)
MOTION_CHECK_EVERY_N_FRAMES = 2

DASHBOARD_HOST = "0.0.0.0"
DASHBOARD_PORT = 5000
