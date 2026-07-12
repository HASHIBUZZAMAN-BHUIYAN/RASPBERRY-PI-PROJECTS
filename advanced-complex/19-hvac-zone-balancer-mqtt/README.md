# Multi-Zone HVAC Balancer with Remote Thermostat Clients

A Pi hub runs a PID-based balancing controller across several HVAC zones, each with its own target temperature; remote ESP32 zone-thermostat clients report local temperature and drive their zone's damper/register motor, while the hub coordinates the central furnace/AC blower and damper positions to keep every zone comfortable without short-cycling the equipment.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board — Pi hub + generic client nodes)
**Boards:**
- **Pi hub (Pi 4B+)** — this repo's lead device: MQTT broker, per-zone PID balancing, central equipment (furnace/AC/blower) relay control, dashboard.
- **ESP32 zone-thermostat clients (x3-6, generic, described only)** — each reads a local temperature sensor and drives a local damper servo/motor based on the hub's per-zone duty-cycle command. Not coded in this repo — see note below.

> As with projects 12/15/20, the ESP32 firmware is described, not built, in this repo. Only the Pi-side hub is implemented here.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| Central furnace/AC blower relay (on hub) | 1-2 |
| ESP32 + local temp sensor + damper servo (per zone, client, described only) | 3-6 |

## Architecture

See [architecture.md](architecture.md). Data flow: each zone's ESP32 client publishes `{"temp_c": ..}` to `hvac/<zone>/temp` every 1-2 minutes and subscribes to `hvac/<zone>/damper_duty` for its commanded damper position; the hub's balancer runs one PID loop per zone comparing that zone's temperature to its setpoint, producing a damper duty-cycle command (0-100% open) published back to the zone; the hub also aggregates all zones' PID demand to decide whether the central blower/furnace/AC should be running at all (if every zone is satisfied, the equipment shuts off entirely rather than idling); every zone's temperature history and every equipment on/off cycle is logged to SQLite for the dashboard, including short-cycle protection (minimum equipment run/rest time).

## Wiring / Connection Guide

| Pi Hub Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | Furnace/heat relay |
| GPIO27 | 13 | AC compressor relay |
| GPIO22 | 15 | Blower fan relay |

ESP32 zone clients (described, not built in this repo): local temperature sensor (e.g. DS18B20) -> ESP32 GPIO; damper servo signal -> ESP32 PWM-capable pin.

## Networking / Protocol

- Mosquitto broker on the hub, port 1883.
- Topic scheme: `hvac/<zone>/temp` (client -> hub), `hvac/<zone>/damper_duty` (hub -> client, retained so a rebooting client immediately knows its last commanded position).
- Flask dashboard on `http://<hub-ip>:5000`.

## Setup & Deployment (in order)

```bash
# 1. Hub Pi
sudo apt install -y mosquitto mosquitto-clients
sudo cp src/pi-hub/mosquitto.conf /etc/mosquitto/conf.d/hvac.conf
sudo systemctl restart mosquitto
pip3 install -r requirements.txt
cp src/pi-hub/.env.example src/pi-hub/.env   # set zone setpoints, MQTT creds

python3 src/pi-hub/hvac_balancer.py   # per-zone PID + equipment control + logging
python3 src/pi-hub/dashboard_app.py   # dashboard, separate terminal

# 2. Each ESP32 zone client: flash with firmware that reads local temp,
#    publishes to hvac/<zone>/temp, and drives its damper servo from
#    hvac/<zone>/damper_duty (build/flash in your ESP32 project repo — not included here)
```

## Known Limitations / Production-Readiness Gaps

- ESP32 firmware is described, not included — see the note above.
- Assumes a single central blower shared across all zones (typical residential zoned HVAC); a fully independent multi-unit system (e.g. separate mini-splits per zone) would need a different equipment-control model.
- Short-cycle protection uses a simple minimum on/off timer, not full equipment-manufacturer-specific staging logic.

## Extension Ideas

- Add occupancy-based setback (lower the setpoint for unoccupied zones) using PIR sensors on each ESP32 client.
- Layer in outdoor temperature compensation so the balancer anticipates load rather than only reacting to indoor temperature drift.
- Log energy-per-degree-day metrics per zone to spot insulation/duct problems over time.
