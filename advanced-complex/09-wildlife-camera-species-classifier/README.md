# Autonomous Wildlife Camera with Species Classification

A motion-triggered wildlife camera that goes beyond generic "something moved": each triggered capture is run through an on-device TFLite species classifier, day/night IR handling keeps captures usable after dark, every sighting is logged with species/confidence to SQLite, and a web dashboard shows a running species tally with historical charts.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 5 — TFLite species classification on every trigger, plus concurrent day/night camera-mode switching, benefits from the Pi 5's extra CPU.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 | 1 |
| Pi NoIR Camera Module (IR-sensitive, for night captures) | 1 |
| PIR motion sensor (weatherproof) | 1 |
| IR illuminator LEDs (850nm, for night captures) | 1 |
| Photoresistor/LDR (day/night detection, via simple RC timing) | 1 |
| Weatherproof enclosure | 1 |
| Status LED | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: a PIR interrupt triggers the capture pipeline; an ambient-light check decides whether to enable IR illuminator LEDs (night mode) or use natural light (day mode) before grabbing a burst of frames; the clearest frame (sharpness-scored via Laplacian variance) is passed to a TFLite species classifier; the sighting (species, confidence, image, day/night mode) is logged to SQLite; a Flask dashboard aggregates sightings into a species tally and a time-of-day activity heatmap.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI camera port | — | Pi NoIR Camera Module ribbon cable |
| GPIO4 | 7 | PIR motion sensor OUT |
| GPIO17 | 11 | IR illuminator LED array (via transistor switch — LEDs draw more than a GPIO pin can supply directly) |
| GPIO27 (with RC timing) | 13 | LDR day/night sensing (charge-time trick, no ADC needed) |
| GPIO22 | 15 | Status LED |

## Networking / Protocol

- Flask dashboard on `http://<pi-ip>:5000` (LAN only by default).
- `GET /api/sightings?species=&hours=` — filtered sighting history.
- `GET /api/tally` — species counts for the summary chart.

## Setup & Run

```bash
sudo apt install -y python3-opencv python3-picamera2
pip3 install -r requirements.txt

# Supply a TFLite wildlife classifier at src/models/species_classifier.tflite
# (e.g. export a MobileNetV2 fine-tuned on iNaturalist/local-species images)

python3 src/wildlife_camera.py   # PIR + capture + classification + logging
python3 src/dashboard_app.py     # species dashboard, separate terminal
```

## Known Limitations / Production-Readiness Gaps

- Ships without a trained model — `src/classifier.py` documents expected input/output shapes; accuracy depends entirely on the model you supply and how well it matches your local fauna.
- PIR sensors false-trigger on wind-blown vegetation and temperature gradients; the sharpness-based frame selection reduces but doesn't eliminate empty/blurry captures being classified.
- No cellular/satellite backhaul — dashboard requires the Pi to be on the same network (or reachable via VPN) as the viewer; remote installs need a cellular modem or store-and-forward sync.

## Extension Ideas

- Add a small solar panel + battery + power-budget-aware duty cycling for a fully off-grid deployment.
- Cross-reference sighting timestamps with sunrise/sunset data to characterize each species' activity pattern.
- Push notable/rare-species sightings to a Telegram channel immediately instead of only the dashboard.
