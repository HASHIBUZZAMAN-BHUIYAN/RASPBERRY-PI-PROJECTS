# Closed-Loop Greenhouse Climate Controller

A PID-controlled greenhouse automation system: temperature, humidity, soil moisture, and light-level sensors feed independent PID/bang-bang control loops that drive a heater, exhaust fan, humidifier, and grow-lights relay bank to hold setpoints — with a REST API for remote setpoint overrides and a historical analytics dashboard.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 4B+ — the control loops run at a slow cadence (seconds), so a 4B+ is plenty even alongside the Flask API and SQLite logging.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| DHT22 temp/humidity sensors (multiple zones) | 3 |
| Capacitive soil moisture sensors (via MCP3008 ADC) | 3 |
| BH1750 light sensor (I2C) | 1 |
| 4-channel relay board (heater, fan, humidifier, grow-lights) | 1 |
| Status LEDs (one per actuator) | 4 |

## Architecture

See [architecture.md](architecture.md). Data flow: sensor-reader threads continuously update a shared in-memory state (guarded by a lock); a control loop running every 10 seconds computes PID output for temperature (heater/fan) and a simple hysteresis band for humidity/soil moisture, then drives the relay bank; every control decision and sensor snapshot is logged to SQLite; a Flask REST API exposes current state, historical data, and setpoint override endpoints (token-authenticated) for remote adjustment; a dashboard renders live gauges and historical charts.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO4 / GPIO17 / GPIO27 | 7 / 11 / 13 | DHT22 zone 1/2/3 data pins |
| GPIO2 (SDA) / GPIO3 (SCL) | 3 / 5 | BH1750 light sensor |
| SPI0 (MOSI/MISO/SCLK/CE0) | 19/21/23/24 | MCP3008 (3 soil moisture channels) |
| GPIO5 | 29 | Relay CH1 — heater |
| GPIO6 | 31 | Relay CH2 — exhaust fan |
| GPIO13 | 33 | Relay CH3 — humidifier |
| GPIO19 | 35 | Relay CH4 — grow-lights |
| GPIO20/21/22/23 | 38/40/15/16 | Actuator status LEDs |

## Networking / Protocol

- Flask REST API on `http://<pi-ip>:5000`, bearer-token auth (`Authorization: Bearer <token>` from `.env`).
- `GET /api/state` — current sensor readings + actuator states (no auth needed, read-only).
- `POST /api/setpoint` — `{"metric": "temperature_c", "value": 24.0}` (auth required).
- `GET /api/history?metric=&hours=` — historical readings for charting.

## Setup & Run

```bash
sudo raspi-config nonint do_spi 0
sudo raspi-config nonint do_i2c 0
pip3 install -r requirements.txt
cp .env.example .env    # set API_TOKEN

python3 src/control_loop.py   # sensors + PID control + relay drive + logging
python3 src/api_server.py     # REST API + dashboard, separate terminal
```

## Known Limitations / Production-Readiness Gaps

- PID gains (`KP`/`KI`/`KD` in `config.py`) are reasonable defaults, not auto-tuned for a specific greenhouse's thermal mass — expect an initial tuning pass.
- No fail-safe hardware interlock — a software crash with a relay left "on" would need a physical thermal cutoff for true production safety (e.g., heater over-temp fuse).
- Single Pi is a single point of failure for climate control; a production system would want a watchdog or a redundant controller.

## Extension Ideas

- Add a weather-forecast feed to pre-emptively adjust setpoints before a cold night.
- Auto-tune PID gains from step-response data collected during a calibration run.
- Add water-level and nutrient-dosing sensors for a full hydroponic control loop.
