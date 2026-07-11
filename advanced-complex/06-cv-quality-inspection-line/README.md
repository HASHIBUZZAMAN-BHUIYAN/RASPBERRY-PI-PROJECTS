# Computer-Vision Quality-Inspection Line

A conveyor-simulation quality-control station: a camera watches items pass an inspection zone, a TFLite defect classifier grades each one in real time, and a reject actuator (servo/solenoid) diverts defective parts — with every inspection logged to SQLite and a live dashboard tracking yield rate and defect-type breakdown.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 5 — real-time TFLite inference at conveyor speed benefits from the Pi 5's faster CPU/NPU-friendly path over a 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 | 1 |
| Pi Camera Module 3 (or USB webcam) | 1 |
| IR break-beam sensor (item-present trigger at inspection zone) | 1 |
| Servo motor (reject-gate actuator) | 1 |
| Conveyor drive (DC motor + relay/H-bridge, or hand-fed for demo) | 1 |
| Green/red indicator LEDs (pass/reject) | 2 |

## Architecture

See [architecture.md](architecture.md). Data flow: the break-beam sensor triggers a frame capture the instant an item is centered in the inspection zone (avoiding the cost of running inference on every frame); the captured frame is classified by a TFLite model (`good` vs. defect-type classes); a closed-loop actuator (servo) is commanded to divert the item if defective; every inspection (image reference, classification, confidence, actuator action) is logged to SQLite; a Flask dashboard shows live yield rate, defect-type Pareto chart, and a reviewable image feed of rejected items.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI camera port | — | Camera Module ribbon cable |
| GPIO4 | 7 | IR break-beam sensor (item-present trigger) |
| GPIO18 (PWM) | 12 | Reject-gate servo signal |
| GPIO23 | 16 | Pass indicator LED (green) |
| GPIO24 | 18 | Reject indicator LED (red) |
| GPIO25 (relay) | 22 | Conveyor motor relay (optional; hand-fed demo skips this) |

## Networking / Protocol

- Flask dashboard on `http://<pi-ip>:5000`.
- `GET /api/stats` — yield rate, total inspected, defect-type counts.
- `GET /api/rejects` — recent rejected-item thumbnails + classification.

## Setup & Run

```bash
sudo apt install -y python3-opencv python3-picamera2
pip3 install -r requirements.txt

# Train or supply a TFLite defect classifier at src/models/defect_classifier.tflite
# (a placeholder random-weight model path is documented in src/classifier.py for demo wiring)

python3 src/inspection_line.py   # camera + classifier + reject actuator + logging
python3 src/dashboard_app.py     # yield dashboard, separate terminal
```

## Known Limitations / Production-Readiness Gaps

- Ships without a trained model — `src/classifier.py` documents the expected input/output tensor shapes so you can drop in a model trained on your actual parts (e.g. via Teachable Machine or a custom Keras model exported to TFLite).
- Break-beam-triggered single-frame capture assumes items pass one at a time and roughly centered; a production line would want encoder-based position tracking for precise timing at higher belt speeds.
- Reject actuator is a single servo gate — fine for small/light parts; heavier parts need a pneumatic pusher with its own controller.

## Extension Ideas

- Add a second camera for multi-angle inspection (top + side) voted together for higher accuracy.
- Log cycle time per item and correlate with defect rate to catch line-speed-induced quality issues.
- Auto-retrain the classifier periodically from operator-corrected dashboard labels (active learning loop).
