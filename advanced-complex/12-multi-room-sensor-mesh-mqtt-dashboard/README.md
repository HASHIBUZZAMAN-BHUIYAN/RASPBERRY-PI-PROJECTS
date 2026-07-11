# Multi-Room Sensor Mesh with MQTT Hub & Historical Dashboard

A Raspberry Pi hub aggregates temperature/humidity/motion readings pushed over MQTT from several low-cost ESP32 sensor nodes scattered around the house, stores everything as a time series, and serves a room-by-room historical dashboard with per-room alerting.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board — Pi hub + generic client nodes)
**Boards:**
- **Pi hub (Pi 4B+)** — this repo's lead device: Mosquitto broker, MQTT-to-SQLite logger, Flask dashboard.
- **ESP32 sensor nodes (x4-6, generic, described only)** — battery/USB-powered ESP32 boards, each running Arduino/MicroPython firmware that reads a DHT22 + PIR and publishes to MQTT every 30-60 seconds. Not coded in this repo (no ESP32-firmware source is included here — see note below); described here for architectural completeness since the Pi is the lead/hub device in this project.

> This project intentionally does not include ESP32 `.ino`/firmware source — only the Pi-side hub is built here. A real deployment would flash each node with simple Arduino firmware that reads its local sensors and does an HTTP POST or MQTT publish to the hub's broker on a timer.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| USB SSD (for SQLite storage growth over time) | 1 |
| Generic ESP32 dev boards (client nodes, described only) | 4-6 |
| DHT22 + PIR per ESP32 node (client-side, described only) | 1 each |

## Architecture

See [architecture.md](architecture.md). Data flow: each ESP32 node publishes `{"temp_c":.., "humidity_pct":.., "motion": bool}` to `sensors/<room>/state` on the hub's Mosquitto broker every 30-60s; a Pi-side subscriber (`sensor_logger.py`) persists every message to SQLite with a room + timestamp; an alert-checker thread flags rooms with no update for longer than `NODE_TIMEOUT_SECONDS` (dead-node detection) as well as out-of-range readings; a Flask dashboard renders current per-room readings plus historical charts and node-health status.

## Wiring / Connection Guide

Pi hub: N/A — network/MQTT only, no GPIO wiring on the hub itself.

ESP32 client nodes (described, not built in this repo): DHT22 data pin -> an ESP32 GPIO with a pull-up resistor; PIR OUT -> another ESP32 GPIO; both read locally and published over Wi-Fi — see your ESP32 project repo for actual pin assignments and firmware.

## Networking / Protocol

- Mosquitto broker on the hub, port 1883, per-node username/password (or a shared pre-shared key at minimum — see Limitations).
- Topic scheme: `sensors/<room>/state` (node -> hub), retained messages so the dashboard always has a last-known value even right after a hub restart.
- Flask dashboard on `http://<hub-ip>:5000`.

## Setup & Deployment (in order)

```bash
# 1. Hub Pi: broker + logger + dashboard
sudo apt install -y mosquitto mosquitto-clients
sudo cp src/pi-hub/mosquitto.conf /etc/mosquitto/conf.d/mesh.conf
sudo systemctl restart mosquitto
pip3 install -r requirements.txt
cp src/pi-hub/.env.example src/pi-hub/.env

python3 src/pi-hub/sensor_logger.py    # MQTT subscriber + SQLite + alert checker
python3 src/pi-hub/dashboard_app.py    # dashboard, separate terminal

# 2. Each ESP32 node: flash with firmware that publishes to
#    mqtt://<hub-ip>:1883 topic sensors/<room>/state every 30-60s
#    (build/flash this in your ESP32 project repo — not included here)
```

## Known Limitations / Production-Readiness Gaps

- ESP32 firmware is described, not included, in this repo — see the note above; a real build needs actual `.ino`/MicroPython source in an ESP32 project.
- Shared MQTT credentials across nodes (documented in `.env.example`) is adequate for a home LAN but not for anything internet-facing — move to per-device certs for a hardened deployment.
- Dead-node detection uses a simple timeout, not a proper MQTT Last Will and Testament (LWT) — adding LWT to each node's firmware would make disconnects instantly visible instead of waiting for the timeout window.

## Extension Ideas

- Add MQTT LWT messages per node for instant offline detection.
- Correlate motion + temperature across rooms to infer occupancy patterns for a smart-heating schedule.
- Add an ESP32-CAM node to the mesh for a lightweight per-room snapshot alongside the sensor data.
