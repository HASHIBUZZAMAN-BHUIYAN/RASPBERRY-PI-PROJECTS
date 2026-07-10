# ANPR License Plate Logger

An automatic number-plate recognition (ANPR) gate system: a camera watches a driveway/entrance, OpenCV locates candidate plate regions, Tesseract OCR reads the plate text, and recognized plates on an allow-list raise a servo-actuated barrier — with every pass (granted or denied) logged to a local SQLite database.

## Difficulty & Board

**Tier:** Advanced
**Board:** Raspberry Pi 5 — plate-region detection + OCR on every frame is noticeably CPU-heavier than simple motion detection, and benefits from the Pi 5's extra performance to keep the gate responsive.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| Raspberry Pi Camera Module 3 (or USB webcam) | 1 |
| Servo motor (barrier arm actuator) or relay-driven gate motor | 1 |
| Green LED (access granted) | 1 |
| Red LED (access denied) | 1 |
| 330 Ω resistor | 2 |
| Weatherproof enclosure (outdoor installs) | 1 |
| Jumper wires | ~6 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI camera port | — | Camera Module ribbon cable |
| GPIO18 | 12 | Barrier servo signal |
| 5V | 2 | Servo power |
| GND | 6 | Servo ground, LED cathodes |
| GPIO17 | 11 | Green LED (access granted) — through 330 Ω |
| GPIO27 | 13 | Red LED (access denied) — through 330 Ω |

## How It Works

Each captured frame is converted to grayscale and run through edge detection + contour analysis to find rectangular regions with a plate-like aspect ratio (a lightweight, classic ANPR pre-filter that avoids needing a full object-detection model). Each candidate region is cropped, thresholded, and passed to `pytesseract` for OCR; the result is cleaned up (uppercased, non-alphanumeric characters stripped) and checked against an `ALLOWED_PLATES` set. A recognized, allow-listed plate raises the green LED and sweeps the barrier servo open for a few seconds before closing; an unrecognized plate flashes red and the barrier stays shut. Every attempt — timestamp, raw OCR text, and granted/denied — is written to `plate_log.db` (SQLite) for a persistent audit trail, and a simple cooldown prevents the same plate from re-triggering the gate repeatedly while still in frame.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip python3-opencv tesseract-ocr python3-picamera2
pip3 install -r requirements.txt

python3 src/anpr_gate.py
```

Edit the `ALLOWED_PLATES` set near the top of `src/anpr_gate.py` with your
own plate numbers (OCR output is noisy — check `plate_log.db` after a test
pass and add the exact string it detected). Press `Ctrl+C` to exit.

## Possible Extensions

- Swap the classic contour-based plate localization for a small trained YOLO/TFLite plate-detector model for much higher accuracy in varied lighting.
- Add an IR illuminator + IR-pass camera filter for reliable night-time reads.
- Expose the SQLite log through a small web dashboard showing recent entries/exits.
