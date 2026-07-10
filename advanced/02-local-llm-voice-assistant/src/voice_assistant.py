#!/usr/bin/env python3
"""
Local LLM Voice Assistant
-------------------------------
Fully offline pipeline: Vosk (offline STT) -> wake-word check ->
either a deterministic smart-home command (GPIO relay) or a locally
hosted LLM via Ollama -> pyttsx3 (offline TTS).

Wiring (BCM numbering):
    GPIO17 -> Relay module IN (demo "light" the assistant controls)
    GPIO27 -> Listening/thinking indicator LED
"""
import json
import os
import re

import pyaudio
import pyttsx3
import requests
from gpiozero import LED, OutputDevice
from vosk import KaldiRecognizer, Model

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "vosk-model-small-en-us-0.15")
WAKE_WORD = "computer"

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2:1b"

RELAY_PIN = 17
INDICATOR_LED_PIN = 27

SAMPLE_RATE = 16000
CHUNK_SIZE = 4000

relay = OutputDevice(RELAY_PIN, active_high=False, initial_value=False)
indicator_led = LED(INDICATOR_LED_PIN)

tts_engine = pyttsx3.init()


def speak(text):
    print(f"Assistant: {text}")
    tts_engine.say(text)
    tts_engine.runAndWait()


def handle_smart_home_command(transcript):
    """Deterministic command matching for simple device control --
    short-circuits the LLM entirely so these stay instant and reliable."""
    text = transcript.lower()
    if re.search(r"turn on the light", text):
        relay.on()
        return "Turning the light on."
    if re.search(r"turn off the light", text):
        relay.off()
        return "Turning the light off."
    return None  # not a recognized command -- fall through to the LLM


def ask_local_llm(prompt):
    """Sends the prompt to a locally hosted Ollama model. Nothing here
    leaves the device -- Ollama serves the model entirely on-Pi."""
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except requests.RequestException as err:
        return f"Sorry, I couldn't reach the local model: {err}"


def listen_for_utterance(recognizer, stream, timeout_chunks=50):
    """Reads audio until Vosk produces a final result or we time out."""
    for _ in range(timeout_chunks):
        data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            text = result.get("text", "")
            if text:
                return text
    return ""


def main():
    print("Loading offline speech model (this can take a few seconds)...")
    model = Model(MODEL_PATH)
    recognizer = KaldiRecognizer(model, SAMPLE_RATE)

    audio = pyaudio.PyAudio()
    stream = audio.open(format=pyaudio.paInt16, channels=1, rate=SAMPLE_RATE,
                         input=True, frames_per_buffer=CHUNK_SIZE)
    stream.start_stream()

    print(f'Voice assistant ready. Say "{WAKE_WORD}" to begin. Ctrl+C to exit.')

    try:
        while True:
            data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
            if not recognizer.AcceptWaveform(data):
                continue
            result_text = json.loads(recognizer.Result()).get("text", "")
            if WAKE_WORD not in result_text.lower():
                continue

            indicator_led.on()
            speak("Yes?")
            utterance = listen_for_utterance(recognizer, stream)

            if not utterance:
                speak("Sorry, I didn't catch that.")
            else:
                print(f"Heard: {utterance}")
                command_reply = handle_smart_home_command(utterance)
                reply = command_reply if command_reply else ask_local_llm(utterance)
                speak(reply)

            indicator_led.off()
    except KeyboardInterrupt:
        pass
    finally:
        stream.stop_stream()
        stream.close()
        audio.terminate()
        indicator_led.off()
        print("\nVoice assistant stopped.")


if __name__ == "__main__":
    main()
