"""Shared configuration for the distributed sensor hub Pi."""
import os
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "sensor_hub.db"

# Maps bearer token -> canonical node_id. A node's token is the source of
# truth for its identity; a request's own node_id field is cross-checked
# against this, not trusted blindly.
NODE_TOKENS = {
    os.getenv("ESP32_NODE_TOKEN", "dev-esp32-token-change-me"): "esp32_node_1",
    os.getenv("ARDUINO_NODE_TOKEN", "dev-arduino-token-change-me"): "arduino_node_1",
}

ARDUINO_SERIAL_PORT = os.getenv("ARDUINO_SERIAL_PORT", "/dev/ttyACM0")
ARDUINO_SERIAL_BAUD = int(os.getenv("ARDUINO_SERIAL_BAUD", "9600"))
ARDUINO_NODE_TOKEN = os.getenv("ARDUINO_NODE_TOKEN", "dev-arduino-token-change-me")

HUB_API_HOST = os.getenv("HUB_API_HOST", "localhost")
HUB_API_PORT = int(os.getenv("HUB_API_PORT", "8000"))

DASHBOARD_PORT = int(os.getenv("DASHBOARD_PORT", "5000"))
