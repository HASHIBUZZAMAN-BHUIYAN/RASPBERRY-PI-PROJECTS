# Autonomous Perimeter Security Mesh (Pi Hub + Pi Zero Satellites)

A hub Pi coordinates several battery/PoE-powered Pi Zero W "satellite" nodes placed around a property's perimeter, each watching for motion via PIR + a low-res camera snapshot; the hub aggregates events into a unified timeline, escalates to a strobe/siren only when multiple satellites or a person-classification check confirm real activity, and serves a live event-timeline dashboard.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board, Pi cluster)
**Boards:**
- **Hub Pi (Pi 5)** — this repo's lead device: MQTT broker, cross-satellite event correlation, person-classification double-check, strobe/siren relay control, dashboard.
- **Pi Zero W satellites (x2-4)** — each with a PIR sensor + camera module, publish a motion event with a snapshot to the hub over MQTT. Identical code runs on every satellite with a different `NODE_ID`/location.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (hub) | 1 |
| Raspberry Pi Zero W (satellite) | 2-4 |
| Pi Camera Module (per satellite) | 1 each |
| PIR motion sensor (per satellite, weatherproof) | 1 each |
| Strobe light + siren (on hub, relay-driven) | 1 each |
| Weatherproof enclosures (per satellite) | 1 each |

## Architecture

See [architecture.md](architecture.md). Data flow: each satellite's PIR triggers a snapshot capture, which is base64-encoded and published to `perimeter/<node_id>/event` on the hub's MQTT broker; the hub's correlator holds a short rolling window of recent events and escalates to "confirmed activity" (triggering the strobe/siren) if either (a) two or more different satellites report within `CORRELATION_WINDOW_SECONDS`, or (b) a single satellite's snapshot passes a lightweight on-hub HOG person-detector check; every event (raw and confirmed) is logged to SQLite with the snapshot, and the dashboard renders a chronological, multi-satellite timeline.

## Wiring / Connection Guide

| Hub Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | Strobe light relay |
| GPIO27 | 13 | Siren relay |

| Satellite Pi Zero W Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI camera port | — | Camera Module ribbon cable |
| GPIO4 | 7 | PIR sensor OUT |

## Networking / Protocol

- Mosquitto broker on the hub, port 1883, per-satellite MQTT credentials.
- Topic scheme: `perimeter/<node_id>/event` (satellite -> hub, retained=false).
- Flask dashboard on `http://<hub-ip>:5000` for the event timeline.

## Setup & Deployment (in order)

```bash
# 1. Hub Pi
sudo apt install -y mosquitto mosquitto-clients python3-opencv
sudo cp src/pi-hub/mosquitto.conf /etc/mosquitto/conf.d/perimeter.conf
sudo systemctl restart mosquitto
pip3 install -r requirements.txt
cp src/pi-hub/.env.example src/pi-hub/.env
python3 src/pi-hub/correlator.py    # event correlation + escalation + logging
python3 src/pi-hub/dashboard_app.py # dashboard, separate terminal

# 2. Each Pi Zero W satellite
sudo apt install -y python3-picamera2
cp src/pi-zero-satellite/.env.example src/pi-zero-satellite/.env  # set HUB_MQTT_HOST, NODE_ID
python3 src/pi-zero-satellite/satellite.py
```

## Known Limitations / Production-Readiness Gaps

- Pi Zero W's single core makes on-satellite person detection impractical — that check intentionally runs on the hub instead, which is why single-satellite events need the extra confirmation step rather than acting immediately.
- No satellite battery/solar power management in this build — outdoor deployments need a power budget plan (duty-cycled Wi-Fi, etc.) not covered here.
- MQTT is unencrypted by default in the sample config — add TLS (see project 11's hub notes) for anything beyond a trusted LAN.

## Extension Ideas

- Add a lightweight TFLite person/vehicle classifier on the hub (same pattern as project 06/09/10) for stronger single-satellite confirmation instead of HOG.
- Add satellite battery-voltage reporting alongside motion events for maintenance alerts.
- Integrate with the multi-camera NVR project (01) so a confirmed perimeter event also triggers a full-res clip from an overview camera.
