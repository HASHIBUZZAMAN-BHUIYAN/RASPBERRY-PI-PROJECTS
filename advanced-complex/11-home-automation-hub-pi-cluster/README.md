# Full Home Automation Hub (Pi Cluster: MQTT Hub + Zigbee Bridge + Relay Nodes)

A three-Pi home automation cluster: a hub Pi runs the MQTT broker, device registry, automation rules engine, and historical analytics dashboard; a second Pi acts as a Zigbee bridge translating a Zigbee USB dongle's sensor/switch traffic onto MQTT; a third Pi (or more) runs physical relay nodes that receive MQTT commands and switch real loads (lamps, fans). This mirrors a real Home-Assistant-style deployment but built from first principles.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board, Pi cluster)
**Boards:**
- **Pi hub (Pi 5)** — Mosquitto MQTT broker, SQLite historical logger, rules engine, Flask analytics dashboard. This repo's lead device.
- **Pi Zigbee bridge (Pi 4B+)** — runs `zigbee2mqtt`-style translation from a Zigbee USB dongle to the hub's MQTT broker.
- **Pi relay node (Pi 4B+, x1-3)** — subscribes to MQTT command topics and drives a physical relay board; the same script runs unmodified on each additional relay-node Pi with a different `NODE_ID`.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (hub) | 1 |
| Raspberry Pi 4B+ (Zigbee bridge) | 1 |
| Raspberry Pi 4B+ (relay node) | 1-3 |
| Zigbee USB dongle (e.g. Sonoff Zigbee 3.0 or ConBee II) | 1 |
| 4-channel relay board (per relay node) | 1 per node |
| Status LEDs | 1 per relay channel |

## Architecture

See [architecture.md](architecture.md). Data flow: Zigbee devices (contact sensors, motion sensors, smart plugs) report to the Zigbee bridge Pi, which republishes their state as MQTT messages on `zigbee/<device>/state`; the hub's rules engine subscribes to all device topics, evaluates automation rules (e.g. "motion in hallway after sunset -> turn on hallway light"), and publishes commands to `home/<room>/<device>/set`; relay-node Pis subscribe to their assigned command topics and physically switch relays, publishing back a `home/<room>/<device>/status` confirmation; every state change and rule firing is logged to the hub's SQLite database for the historical analytics dashboard.

## Wiring / Connection Guide

| Device | Pin | Connects To |
|---|---|---|
| Zigbee bridge Pi | USB | Zigbee USB dongle |
| Relay node Pi | GPIO5 / GPIO6 / GPIO13 / GPIO19 (physical 29/31/33/35) | Relay CH1-4 |
| Relay node Pi | GPIO20-23 (physical 38/40/15/16) | Per-channel status LEDs |
| Hub Pi | — | Ethernet/Wi-Fi only, no GPIO required |

## Networking / Protocol

- Mosquitto MQTT broker on the hub Pi, port 1883 (or 8883 for TLS — recommended for anything beyond a LAN-only lab setup), username/password auth via `.env`.
- Topic scheme: `zigbee/<device_id>/state` (bridge -> hub), `home/<room>/<device>/set` (hub -> relay nodes), `home/<room>/<device>/status` (relay nodes -> hub).
- Flask dashboard on `http://<hub-ip>:5000` for historical analytics and manual overrides.

## Setup & Deployment (in order)

```bash
# 1. Hub Pi: install and configure Mosquitto
sudo apt install -y mosquitto mosquitto-clients
sudo cp src/pi-hub/mosquitto.conf /etc/mosquitto/conf.d/hub.conf
sudo systemctl restart mosquitto
cp src/pi-hub/.env.example src/pi-hub/.env   # set MQTT credentials
pip3 install -r requirements.txt
python3 src/pi-hub/rules_engine.py     # automation rules + historical logging
python3 src/pi-hub/dashboard_app.py    # analytics dashboard, separate terminal

# 2. Zigbee bridge Pi: plug in the Zigbee dongle, point at the hub's broker
cp src/pi-zigbee-bridge/.env.example src/pi-zigbee-bridge/.env  # set HUB_MQTT_HOST
python3 src/pi-zigbee-bridge/zigbee_bridge.py

# 3. Relay node Pi(s): set a unique NODE_ID per physical Pi, point at hub broker
cp src/pi-relay-node/.env.example src/pi-relay-node/.env  # set HUB_MQTT_HOST, NODE_ID, ROOM
python3 src/pi-relay-node/relay_node.py
```

## Known Limitations / Production-Readiness Gaps

- This demo's "Zigbee bridge" simulates device state translation rather than wrapping a full `zigbee2mqtt` install — swap in real `zigbee2mqtt` for actual Zigbee hardware support; the MQTT topic contract stays the same.
- Mosquitto is configured with username/password auth here, not per-device certificates — a production install should move to mutual TLS for the relay nodes.
- No broker high-availability — if the hub Pi is down, relay nodes can't receive commands (they fail safe by holding last state, not fail open).

## Extension Ideas

- Add Node-RED on the hub for a visual automation rule editor instead of hand-written Python rules.
- Add a battery-backed hub (UPS HAT) so automations survive short power blips.
- Bridge to Home Assistant via its MQTT integration for a richer UI while keeping this cluster's broker as the backend.
