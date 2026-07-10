# Local LLM Voice Assistant

A fully offline voice assistant: a wake-word-triggered microphone pipeline transcribes speech locally, sends it to a locally-hosted LLM (via Ollama) for a response, speaks the answer back through a speaker, and can act on simple smart-home commands ("turn on the light") by driving a relay — no cloud API calls involved anywhere in the pipeline.

## Difficulty & Board

**Tier:** Advanced
**Board:** Raspberry Pi 5 — running even a small quantized local LLM (e.g. a 1-3B parameter model via Ollama) plus offline speech recognition needs the Pi 5's extra CPU headroom and faster memory bandwidth over the 4B+ to keep response latency usable.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (8GB+ recommended, with microSD/SSD, power supply) | 1 |
| USB microphone (or USB headset) | 1 |
| Speaker (3.5mm or USB) | 1 |
| 5V relay module (demo smart-home action target) | 1 |
| LED (listening/thinking indicator) | 1 |
| 330 Ω resistor | 1 |
| Jumper wires | ~6 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| USB port | — | USB microphone |
| 3.5mm audio jack (or USB) | — | Speaker |
| GPIO17 | 11 | Relay module IN (demo "light" the assistant can control) |
| 5V | 2 | Relay module VCC |
| GND | 6 | Relay module GND, LED cathode |
| GPIO27 | 13 | LED (lit while listening/thinking) — through 330 Ω |

## How It Works

`Vosk` provides fully offline, on-device speech-to-text — the script continuously listens to short audio chunks from the microphone and checks the running transcript for the wake word ("computer"). Once triggered, the LED lights, and the next utterance is transcribed and sent as a prompt to a locally-running LLM served by **Ollama** (`http://localhost:11434`) — no request ever leaves the device. Before falling through to the general-purpose LLM, the script first checks the transcript against a small table of smart-home command patterns (e.g. "turn on the light" / "turn off the light"); a match short-circuits straight to a GPIO relay toggle instead of going to the LLM, so simple device control stays instant and deterministic while everything else gets a real generated answer. Responses are spoken back with `pyttsx3`, an offline text-to-speech engine.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip espeak portaudio19-dev
pip3 install -r requirements.txt

# Install Ollama and pull a small local model (see https://ollama.com)
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2:1b

# Download a Vosk offline speech model (small English model)
mkdir -p src/models && cd src/models
wget https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
unzip vosk-model-small-en-us-0.15.zip && cd ../..

python3 src/voice_assistant.py
```

Say "computer" to wake it, then speak your question or command. Press
`Ctrl+C` to exit.

## Possible Extensions

- Add a hardware push-to-talk button as an alternative/backup to wake-word detection for noisy environments.
- Expand the smart-home command table to cover more devices (fan, thermostat) mapped to more relay channels.
- Add conversational memory (a rolling context window of recent turns) so follow-up questions work naturally.
