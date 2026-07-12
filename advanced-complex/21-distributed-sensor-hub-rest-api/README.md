# Distributed Sensor Hub with Token-Authenticated REST API

A Raspberry Pi runs a FastAPI REST service with token-authenticated ingestion and a SQLite time-series store, aggregating readings pushed from two remote companion devices: an ESP32 sensor node (native Wi-Fi, posts directly) and an Arduino Uno sensor node (no native networking — relays over USB-serial to a small always-on bridge script running on the Pi). This is a cross-repo flagship: the ESP32 and Arduino firmware live inside this repo's project folder as companion device code, even though those board families aren't otherwise part of this repo's project pool.

## Board(s) Used + Role

| Board | Role |
|---|---|
| **Raspberry Pi 4B+ or 5** | Lead device / hub. Runs the FastAPI REST API, bearer-token auth middleware, SQLite storage, a query/analytics endpoint, and the serial bridge for the Arduino node. |
| **ESP32 dev board** | Remote sensor node. Reads a DHT22 temperature/humidity sensor over Wi-Fi and POSTs readings directly to the Pi hub's REST API with a bearer token. |
| **Arduino Uno (or similar)** | Remote sensor node without native networking. Reads an LM35 temperature sensor and sends readings over USB-serial to the Pi; a small bridge script on the Pi (`src/pi-hub/serial_bridge.py`) reads that serial stream and POSTs it into the same REST API using its own bearer token, so from the API's point of view it's just another authenticated client. |

## Full Component / Parts List

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ or 5 | 1 |
| ESP32 dev board (e.g. ESP32-DevKitC) | 1 |
| DHT22 temperature/humidity sensor (ESP32 node) | 1 |
| Arduino Uno (or Nano/Mega) | 1 |
| LM35 analog temperature sensor (Arduino node) | 1 |
| USB cable (Arduino <-> Pi, for the serial bridge) | 1 |

## Architecture

See [architecture.md](architecture.md) for the full diagram. Data flow in short: the ESP32 node reads its sensor and `POST`s JSON directly to the Pi's REST API over Wi-Fi with its bearer token; the Arduino node reads its sensor and writes a compact line-based message over USB-serial, which `serial_bridge.py` (running continuously on the Pi) parses and forwards into the *same* REST endpoint using its own bearer token — so both devices ultimately look identical to the API layer, just arriving via different transports. All readings land in one SQLite table; a query/analytics endpoint computes per-node min/max/avg over a time window; a small Flask-served dashboard (separate from the FastAPI service, reverse-proxied together for convenience) visualizes recent readings per node.

## Wiring / Connection Guide

Pi hub: N/A for sensors (network + one USB-serial connection to the Arduino only — see wiring/wiring.md).

| Device | Pin | Connects To |
|---|---|---|
| ESP32 | GPIO4 (with 10k pull-up) | DHT22 data pin |
| ESP32 | 3.3V / GND | DHT22 power |
| Arduino Uno | A0 | LM35 analog output |
| Arduino Uno | 5V / GND | LM35 power |
| Arduino Uno | USB | Pi hub USB port (serial bridge transport) |

## Networking / Protocol Details

- **REST API:** FastAPI on `http://<pi-ip>:8000`.
- **Auth method:** Bearer token in the `Authorization: Bearer <token>` header. Each node has its own token defined in `.env` (`ESP32_NODE_TOKEN`, `ARDUINO_NODE_TOKEN`); the serial bridge authenticates as the Arduino node using its token when it forwards parsed readings.
- **Endpoints:**
  - `POST /api/v1/readings` — ingest a reading `{"node_id": "...", "sensor_type": "temperature", "value": 23.4, "unit": "C"}` (auth required).
  - `GET /api/v1/readings?node_id=&since=&limit=` — query recent readings (auth required).
  - `GET /api/v1/analytics/summary?node_id=&hours=` — min/max/avg over a time window (auth required).
  - `GET /health` — liveness check (no auth).
- Companion dashboard (Flask) on `http://<pi-ip>:5000`, reads the same SQLite file read-only.

## Setup & Deployment (in order)

```bash
# 1. Pi hub
pip3 install -r requirements.txt
cp .env.example .env   # set ESP32_NODE_TOKEN and ARDUINO_NODE_TOKEN to long random values

cd src/pi-hub && uvicorn api:app --host 0.0.0.0 --port 8000   # REST API
python3 dashboard_app.py                                        # dashboard, separate terminal
python3 serial_bridge.py                                        # Arduino serial-to-REST bridge, separate terminal

# 2. ESP32 node
# Open src/esp32-node/esp32_sensor_node.ino in the Arduino IDE / PlatformIO,
# set WIFI_SSID/WIFI_PASSWORD/HUB_HOST/ESP32_NODE_TOKEN at the top, flash it.

# 3. Arduino node
# Open src/arduino-node/arduino_sensor_node.ino, flash it to the Arduino,
# then connect it to the Pi hub over USB — serial_bridge.py picks up its
# readings automatically (no Wi-Fi config needed on the Arduino side).
```

## Known Limitations / What Would Be Needed for Production

- Tokens are shared per-node-role, not per-physical-device — a production fleet with many identical node types would want per-device tokens issued from a small provisioning endpoint instead of hardcoded `.env` values.
- SQLite is fine at this scale (two nodes, modest reading frequency) but would need to move to a proper time-series database (InfluxDB/TimescaleDB) for many more nodes or higher-frequency ingestion.
- The serial bridge assumes a single Arduino on a fixed `/dev/ttyUSB0`/`/dev/ttyACM0` — a multi-Arduino setup would need per-port node mapping.
- No TLS on the REST API in this minimal build — put it behind a reverse proxy (nginx/Caddy) with HTTPS for anything beyond a LAN.

## Related Cross-Repo Companion Writeups

This project is coordinated with two sibling flagship projects built independently in their own repos, which document the same ESP32/Arduino firmware from their own perspective:
- Fuller ESP32-side writeup: see `ESP32-PROJECTS`'s root README.
- Fuller Arduino-side writeup: see `ARDUINO-PROJECTS`'s root README.

## Extension Ideas

- Add a third node type (e.g. a Pi Zero with a camera) publishing image-derived readings (e.g. brightness) through the same API for a truly heterogeneous fleet.
- Add per-node rate limiting to the auth middleware to protect against a misbehaving node flooding the ingestion endpoint.
- Replace the shared per-role tokens with short-lived JWTs issued after a one-time device-registration handshake.
