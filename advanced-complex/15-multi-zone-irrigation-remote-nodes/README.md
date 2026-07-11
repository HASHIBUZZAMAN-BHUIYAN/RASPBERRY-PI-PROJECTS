# Whole-Home Multi-Zone Irrigation Controller with Remote Soil-Sensor Nodes

A Pi hub drives a multi-zone sprinkler valve manifold using soil-moisture readings pushed from remote ESP32 sensor nodes buried in each zone, closed-loop adjusting watering duration per zone, skipping scheduled runs when rain is forecast, and logging every watering cycle for a historical dashboard.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board — Pi hub + generic client nodes)
**Boards:**
- **Pi hub (Pi 4B+)** — this repo's lead device: MQTT broker, irrigation scheduler/closed-loop logic, valve relay control, weather API integration, dashboard.
- **ESP32 soil-moisture nodes (x4-8 zones, generic, described only)** — battery/solar-powered ESP32 boards, each publishing a zone's soil-moisture reading over MQTT every 15-30 minutes (deep-sleep between readings for battery life). Not coded in this repo — see note below.

> As with project 12, the ESP32 firmware is described, not built, in this repo. Only the Pi-side hub is implemented here.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| Sprinkler valve manifold + relay board (one relay per zone) | 1 (4-8 channels) |
| Rain sensor (optional local backup to the weather API) | 1 |
| ESP32 + capacitive soil moisture probe (per zone, client, described only) | 4-8 |

## Architecture

See [architecture.md](architecture.md). Data flow: each zone's ESP32 node wakes periodically, reads its soil probe, publishes `{"moisture_pct": ..}` to `irrigation/<zone>/moisture`, and goes back to deep sleep; the hub's scheduler evaluates each zone at its configured watering window, checking (a) current soil moisture against a target threshold, (b) a rain forecast check against a weather API, and (c) a rain sensor override if wired; a zone waters only if moisture is below threshold AND no rain is expected/detected; every watering decision (watered / skipped + reason) and each zone's soil-moisture history is logged to SQLite for the dashboard.

## Wiring / Connection Guide

| Pi Hub Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO5 / GPIO6 / GPIO13 / GPIO19 (+ more for 5-8 zones) | 29/31/33/35 | Zone valve relays 1-4 (+) |
| GPIO26 | 37 | Rain sensor (digital, optional) |

ESP32 zone nodes (described, not built in this repo): capacitive soil probe analog output -> ESP32 ADC pin, deep-sleep wake timer configured in firmware.

## Networking / Protocol

- Mosquitto broker on the hub, port 1883.
- Topic scheme: `irrigation/<zone>/moisture` (node -> hub, retained).
- OpenWeatherMap (or similar) REST API polled by the hub for rain-forecast checks (`.env` holds the API key).
- Flask dashboard on `http://<hub-ip>:5000`.

## Setup & Deployment (in order)

```bash
# 1. Hub Pi
sudo apt install -y mosquitto mosquitto-clients
sudo cp src/pi-hub/mosquitto.conf /etc/mosquitto/conf.d/irrigation.conf
sudo systemctl restart mosquitto
pip3 install -r requirements.txt
cp src/pi-hub/.env.example src/pi-hub/.env   # set WEATHER_API_KEY, MQTT creds, ZONE_SCHEDULE

python3 src/pi-hub/irrigation_scheduler.py   # moisture subscriber + scheduler + valve control + logging
python3 src/pi-hub/dashboard_app.py          # dashboard, separate terminal

# 2. Each ESP32 zone node: flash with firmware that deep-sleeps, wakes every
#    15-30 min, reads its soil probe, and publishes to the hub's broker
#    (build/flash this in your ESP32 project repo — not included here)
```

## Known Limitations / Production-Readiness Gaps

- ESP32 firmware is described, not included — see the note above.
- Weather API dependency means a network outage falls back to soil-moisture-only decisions (documented fail-open behavior — waters based on moisture even without a rain check, rather than failing to water at all).
- No flow-based leak detection on the irrigation lines themselves — see project 07 for a general-purpose water leak/flow system that could be combined with this one.

## Extension Ideas

- Add per-zone flow meters to detect a stuck-open valve or burst irrigation line mid-cycle.
- Layer in evapotranspiration-based watering duration (not just on/off) using temperature + humidity + solar data.
- Add a manual override switch per zone at the hub for immediate hand-watering without disturbing the schedule.
