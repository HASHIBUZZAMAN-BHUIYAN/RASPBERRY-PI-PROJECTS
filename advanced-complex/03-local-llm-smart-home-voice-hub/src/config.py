"""Shared configuration for the local LLM smart-home voice hub."""
import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

VOSK_MODEL_PATH = "src/models/vosk-model-small-en-us"

MQTT_BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
MQTT_BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")

RELAY_ACTIVE_LOW = True
RELAY_PINS = {
    "living_room": 5,
    "kitchen": 6,
    "fan": 13,
    "spare": 19,
}
LISTENING_LED_PIN = 26

WAKE_WORD = "hey pi"
DB_PATH = "src/commands.db"

SYSTEM_PROMPT = """You are a smart-home intent parser. Given a spoken command
transcript, respond with ONLY a JSON object of the form:
{"action": "<one of: lights_on, lights_off, fan_on, fan_off, unknown>", "room": "<room name or null>"}
No prose, no markdown, JSON only."""
