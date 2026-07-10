# AI Security Camera with Motion Alerts

A camera-based security system that uses on-device computer vision to distinguish "something moved" from "a person is here," saves short video clips of real events, and pushes an instant Telegram alert with a snapshot — instead of flooding you with false alerts from a passing cat or headlight glare.

## Difficulty & Board

**Tier:** Advanced
**Board:** Raspberry Pi 5 — real-time OpenCV frame differencing plus a person-detection HOG classifier on every trigger is meaningfully faster on the Pi 5's CPU than a 4B+, keeping alert latency low.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| Raspberry Pi Camera Module 3 (or any Picamera2-compatible camera) | 1 |
| PIR motion sensor (cheap pre-filter before waking the camera pipeline) | 1 |
| Status LED | 1 |
| 330 Ω resistor | 1 |
| Jumper wires | ~4 |
| Network connection | — |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI camera port | — | Camera Module ribbon cable |
| 5V | 2 | PIR sensor VCC |
| GND | 6 | PIR sensor GND, LED cathode |
| GPIO4 | 7 | PIR sensor OUT |
| GPIO17 | 11 | Status LED (through 330 Ω) — lit while actively recording |

## How It Works

A cheap PIR sensor acts as a low-power "wake" trigger so the camera pipeline doesn't have to run OpenCV on every single frame around the clock. Once the PIR fires, the script starts pulling frames from the Picamera2 pipeline and runs OpenCV background-subtraction frame differencing to confirm real motion (filtering out PIR false triggers from heat drafts, etc.), then runs OpenCV's built-in HOG+SVM pedestrian detector on the motion region to check specifically for a person-shaped object rather than any moving blob (a cat, blowing leaves, headlights). Only when a person is confirmed does it: light the status LED, save a short MP4 clip (using OpenCV's `VideoWriter`) plus a JPEG snapshot, and POST the snapshot to a Telegram bot chat for an instant push alert. All events are also logged to CSV.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip python3-opencv python3-picamera2
pip3 install -r requirements.txt

# Edit TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID near the top of the script first
python3 src/ai_security_camera.py
```

Clips and snapshots are saved under `src/clips/` (created automatically).
Press `Ctrl+C` to stop.

## Possible Extensions

- Swap the HOG detector for a lightweight on-device model (e.g. MobileNet-SSD via TFLite) for faster, more accurate person/vehicle/package classification.
- Add face recognition to distinguish household members from strangers and only alert on the latter.
- Store clips to a NAS (see the `home-nas-automated-backup` project) instead of local storage for longer retention.
