# Distributed Structural Vibration Monitoring Network (Pi Cluster)

A hub Pi aggregates FFT-processed vibration signatures from multiple accelerometer-equipped Pi nodes mounted at different points in a building/structure, storing a rolling time series per node and alerting when any node's vibration signature deviates from its established baseline — useful for monitoring machinery foundations, bridges, or building sway.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board, Pi cluster)
**Boards:**
- **Hub Pi (Pi 4B+)** — this repo's lead device: MQTT broker, baseline-deviation analytics, historical dashboard.
- **Vibration node Pis (Pi Zero 2 W or Pi 4B+, x3+)** — each with an accelerometer, computes an FFT locally and publishes a compact spectral summary (not raw waveform, to keep bandwidth low) to the hub. Identical code on each node with a different `NODE_ID`/mount location.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (hub) | 1 |
| Raspberry Pi Zero 2 W (vibration node) | 3+ |
| ADXL345 accelerometer (I2C, per node) | 1 each |
| Rigid mounting hardware (per node) | 1 each |

## Architecture

See [architecture.md](architecture.md). Data flow: each node samples its accelerometer at a fixed rate, computes an FFT over a rolling window, extracts a compact feature vector (dominant frequency, peak magnitude, RMS energy) rather than shipping raw waveforms, and publishes that summary to `vibration/<node_id>/spectrum` every few seconds; the hub maintains an exponentially-updated baseline per node (per-feature mean/std) and flags a deviation alert when a new reading is more than `DEVIATION_SIGMA` standard deviations from baseline for `MIN_CONSECUTIVE_READINGS` in a row; all readings and alerts are logged to SQLite for the historical dashboard.

## Wiring / Connection Guide

Hub Pi: N/A — network/MQTT + SQLite + dashboard only.

| Vibration Node Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA) / GPIO3 (SCL) | 3 / 5 | ADXL345 SDA/SCL |
| 3.3V / GND | 1 / 9 | ADXL345 VCC/GND |

## Networking / Protocol

- Mosquitto broker on the hub, port 1883.
- Topic scheme: `vibration/<node_id>/spectrum` (node -> hub).
- Flask dashboard on `http://<hub-ip>:5000`.

## Setup & Deployment (in order)

```bash
# 1. Hub Pi
sudo apt install -y mosquitto mosquitto-clients
sudo cp src/pi-hub/mosquitto.conf /etc/mosquitto/conf.d/vibration.conf
sudo systemctl restart mosquitto
pip3 install -r requirements.txt
cp src/pi-hub/.env.example src/pi-hub/.env
python3 src/pi-hub/baseline_monitor.py   # subscriber + baseline deviation detection + logging
python3 src/pi-hub/dashboard_app.py      # dashboard, separate terminal

# 2. Each vibration node Pi
sudo raspi-config nonint do_i2c 0
cp src/pi-vibration-node/.env.example src/pi-vibration-node/.env  # set HUB_MQTT_HOST, NODE_ID
python3 src/pi-vibration-node/vibration_node.py
```

## Known Limitations / Production-Readiness Gaps

- Baselines are established live (no dedicated "calibration mode") — deploy each node for at least a full day of normal operation before trusting its deviation alerts, or the baseline will be noisy.
- ADXL345 is a general-purpose accelerometer, not a purpose-built seismic/structural sensor — for real bridge/building-sway monitoring, a higher-precision MEMS or piezoelectric sensor would be needed.
- No node time-synchronization beyond NTP — cross-node event correlation (e.g. "did the whole building shake, or just this corner") is approximate, not sample-accurate.

## Extension Ideas

- Add cross-node correlation to distinguish a localized issue (one machine's bearing failing) from a building-wide event (seismic activity, traffic).
- Feed the feature vectors into a simple anomaly-detection model (e.g. isolation forest) instead of a per-feature sigma threshold for more nuanced detection.
- Add an SMS/Telegram alert path in addition to the dashboard for after-hours monitoring.
