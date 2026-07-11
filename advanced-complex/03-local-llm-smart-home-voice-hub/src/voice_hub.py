"""
Local LLM Smart-Home Voice Hub — main pipeline.

Wake word -> offline STT (Vosk) -> local LLM intent parsing (Ollama) ->
action dispatch (GPIO/MQTT) -> SQLite audit log. Fully offline except for
the optional MQTT broker, which can also run on the same LAN.
"""
import json
import queue
import sqlite3
import time
from datetime import datetime

import requests
import sounddevice as sd
import vosk

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    MQTT_AVAILABLE = False

import config

audio_queue: "queue.Queue[bytes]" = queue.Queue()


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            transcript TEXT,
            llm_raw TEXT,
            action TEXT,
            room TEXT,
            result TEXT
        )
    """)
    conn.commit()
    conn.close()


def log_command(transcript, llm_raw, action, room, result):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO commands (ts, transcript, llm_raw, action, room, result) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (datetime.now().isoformat(), transcript, llm_raw, action, room, result),
    )
    conn.commit()
    conn.close()


def setup_gpio():
    if not GPIO_AVAILABLE:
        return
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(config.LISTENING_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
    for pin in config.RELAY_PINS.values():
        GPIO.setup(pin, GPIO.OUT, initial=GPIO.HIGH if config.RELAY_ACTIVE_LOW else GPIO.LOW)


def set_relay(room: str, on: bool):
    if not GPIO_AVAILABLE or room not in config.RELAY_PINS:
        return
    pin = config.RELAY_PINS[room]
    active = (not on) if config.RELAY_ACTIVE_LOW else on
    GPIO.output(pin, GPIO.LOW if active else GPIO.HIGH)


def get_mqtt_client():
    if not MQTT_AVAILABLE:
        return None
    client = mqtt.Client()
    if config.MQTT_USERNAME:
        client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.connect(config.MQTT_BROKER_HOST, config.MQTT_BROKER_PORT, keepalive=30)
    client.loop_start()
    return client


def query_llm(transcript: str) -> str:
    resp = requests.post(
        f"{config.OLLAMA_URL}/api/generate",
        json={
            "model": config.OLLAMA_MODEL,
            "system": config.SYSTEM_PROMPT,
            "prompt": transcript,
            "stream": False,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("response", "")


def parse_intent(llm_raw: str) -> dict:
    try:
        start = llm_raw.index("{")
        end = llm_raw.rindex("}") + 1
        return json.loads(llm_raw[start:end])
    except (ValueError, json.JSONDecodeError):
        return {"action": "unknown", "room": None}


def dispatch_action(intent: dict, mqtt_client) -> str:
    action = intent.get("action", "unknown")
    room = intent.get("room")

    if action == "lights_on" and room in config.RELAY_PINS:
        set_relay(room, True)
        return f"turned on lights in {room}"
    if action == "lights_off" and room in config.RELAY_PINS:
        set_relay(room, False)
        return f"turned off lights in {room}"
    if action == "fan_on":
        set_relay("fan", True)
        return "turned fan on"
    if action == "fan_off":
        set_relay("fan", False)
        return "turned fan off"
    if mqtt_client and room:
        mqtt_client.publish(f"home/{room}/device/set", json.dumps(intent))
        return f"forwarded to MQTT for {room}"
    return "rejected: unrecognized or unsupported action"


def audio_callback(indata, frames, time_info, status):
    audio_queue.put(bytes(indata))


def listen_for_wake_word(recognizer: vosk.KaldiRecognizer) -> bool:
    """Blocks until WAKE_WORD is heard in a recognized phrase."""
    while True:
        data = audio_queue.get()
        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            text = result.get("text", "").lower()
            if config.WAKE_WORD in text:
                return True


def capture_command(recognizer: vosk.KaldiRecognizer, timeout=6) -> str:
    """Collects audio for a short window after wake and returns the transcript."""
    start = time.time()
    while time.time() - start < timeout:
        data = audio_queue.get()
        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            text = result.get("text", "").strip()
            if text:
                return text
    return ""


def main():
    init_db()
    setup_gpio()
    mqtt_client = get_mqtt_client()

    model = vosk.Model(config.VOSK_MODEL_PATH)
    wake_recognizer = vosk.KaldiRecognizer(model, 16000)
    command_recognizer = vosk.KaldiRecognizer(model, 16000)

    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16",
                            channels=1, callback=audio_callback):
        print("Voice hub running. Say the wake word to issue a command. Ctrl+C to stop.")
        try:
            while True:
                if listen_for_wake_word(wake_recognizer):
                    if GPIO_AVAILABLE:
                        GPIO.output(config.LISTENING_LED_PIN, GPIO.HIGH)
                    transcript = capture_command(command_recognizer)
                    if GPIO_AVAILABLE:
                        GPIO.output(config.LISTENING_LED_PIN, GPIO.LOW)

                    if not transcript:
                        continue

                    llm_raw = query_llm(transcript)
                    intent = parse_intent(llm_raw)
                    result = dispatch_action(intent, mqtt_client)
                    log_command(transcript, llm_raw, intent.get("action"),
                                intent.get("room"), result)
                    print(f"'{transcript}' -> {intent} -> {result}")
        except KeyboardInterrupt:
            print("Stopped.")
        finally:
            if GPIO_AVAILABLE:
                GPIO.cleanup()


if __name__ == "__main__":
    main()
