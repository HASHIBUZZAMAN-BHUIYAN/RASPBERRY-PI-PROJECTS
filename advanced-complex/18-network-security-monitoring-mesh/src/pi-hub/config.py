"""Shared configuration for the network security monitoring hub."""
import os
from dotenv import load_dotenv

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_TLS_PORT = int(os.getenv("MQTT_TLS_PORT", "8883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "security_hub")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")
CA_CERT_PATH = os.getenv("CA_CERT_PATH", "src/pi-hub/certs/ca.crt")

DB_PATH = "src/pi-hub/security.db"
DASHBOARD_PORT = 5443

CORRELATION_WINDOW_SECONDS = 300
