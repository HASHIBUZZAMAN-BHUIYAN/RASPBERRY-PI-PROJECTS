# Local LLM Smart-Home Voice Hub with Action Dashboard & Audit Log

A fully offline voice assistant that goes beyond speech-in/speech-out: wake-word detection, local speech-to-text, a locally hosted LLM for intent parsing, an action-execution layer that drives real GPIO/MQTT smart-home devices, and a Flask dashboard showing a live, searchable audit log of every command and action taken.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 5 (8GB) — running Vosk STT, a quantized LLM via Ollama, and TTS concurrently needs the Pi 5's extra RAM/CPU headroom.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (8GB) | 1 |
| USB microphone (or ReSpeaker HAT) | 1 |
| USB/3.5mm speaker | 1 |
| Relay board (4-channel, for lights/fan/appliance demo actions) | 1 |
| Status LED (listening indicator) | 1 |
| 330 Ω resistor | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: a wake-word thread listens continuously on the mic; once triggered, audio is streamed to Vosk for offline STT; the resulting text is sent to a locally hosted LLM (via Ollama) with a system prompt constraining it to emit structured JSON intents (`{"action": "lights_on", "room": "kitchen"}`); an action-dispatcher module maps recognized intents to GPIO relay toggles or MQTT publishes to other smart devices; every command, transcript, LLM response, and resulting action is written to a SQLite audit table; a Flask dashboard polls that table for a live-updating activity feed.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO5 | 29 | Relay CH1 (demo: living room light) |
| GPIO6 | 31 | Relay CH2 (demo: kitchen light) |
| GPIO13 | 33 | Relay CH3 (demo: fan) |
| GPIO19 | 35 | Relay CH4 (spare) |
| GPIO26 | 37 | Listening-status LED (+330 Ω to GND) |
| USB | — | Microphone, speaker |

## Networking / Protocol

- Ollama LLM server runs locally on `localhost:11434` — no external network calls, fully offline.
- Optional MQTT publish to `home/<room>/<device>/set` for actions targeting non-GPIO devices (e.g. smart plugs already on the network).
- Flask dashboard on `http://<pi-ip>:5000`, polls `/api/log` for the audit feed.

## Setup & Run

```bash
# 1. Install Ollama and pull a small local model
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2:3b

# 2. Python env
pip3 install -r requirements.txt
python3 -m venv .venv && source .venv/bin/activate  # optional

# 3. Download a Vosk small English model into src/models/vosk-model-small-en-us/

# 4. Run the hub (voice pipeline + action dispatcher + audit logger)
python3 src/voice_hub.py

# 5. Run the dashboard in a second terminal
python3 src/dashboard_app.py
```

## Known Limitations / Production-Readiness Gaps

- LLM intent parsing is prompt-constrained, not schema-validated against a formal grammar — malformed JSON from the model is caught and logged as a failed action rather than silently mis-executed.
- No multi-user voice recognition — any voice triggers the wake word equally; add speaker verification for access control on sensitive actions.
- Dashboard has no auth; restrict to LAN or add a reverse proxy with basic auth before wider exposure.

## Extension Ideas

- Add speaker diarization so the audit log records *who* issued each command.
- Chain to Home Assistant's REST API instead of raw GPIO/MQTT for a much larger device catalog.
- Add a "confirm before executing" mode for high-impact actions (door locks, security system disarm).
