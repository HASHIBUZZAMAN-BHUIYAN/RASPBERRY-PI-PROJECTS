# Whole-House Water Leak & Flow Monitoring System with Auto-Shutoff

A closed-loop water safety system: a flow meter on the main line plus moisture sensors at high-risk points (under sinks, near the water heater, basement floor) feed a decision loop that can automatically close a motorized shutoff valve on leak detection or abnormal continuous flow, with full historical logging and Telegram alerting.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 4B+ — interrupt-driven flow counting plus a handful of digital moisture inputs is light CPU load; a 4B+ is sufficient.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| Hall-effect water flow sensor (e.g. YF-S201, pulse output) | 1 |
| Motorized ball valve shutoff (e.g. 12V/24V actuator, relay-driven) | 1 |
| Water leak/moisture sensor probes | 4 |
| Water pressure sensor (analog, via MCP3008) | 1 |
| Buzzer + status LED | 1 each |
| Manual override button (re-open valve after auto-shutoff) | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: the flow sensor's pulse output is counted via a GPIO interrupt to derive real-time L/min; moisture probes are polled digitally; pressure is sampled via the MCP3008 ADC; a decision loop evaluates three closed-loop rules — (1) any moisture probe wet -> immediate valve close, (2) continuous flow above a "no legitimate use should run this long" duration -> valve close (catches a burst pipe/left-open tap), (3) zero pressure with flow expected -> flag possible upstream failure; every event and flow/pressure reading is logged to SQLite; a Telegram bot pushes an alert with the trigger reason the moment the valve closes; a manual button + REST endpoint re-opens the valve after the issue is checked.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO4 | 7 | Flow sensor pulse output |
| GPIO17 / GPIO27 / GPIO22 / GPIO23 | 11 / 13 / 15 / 16 | Moisture probes 1-4 (digital, dry=HIGH/wet=LOW via comparator boards) |
| SPI0 (MOSI/MISO/SCLK/CE0) | 19/21/23/24 | MCP3008 (pressure sensor channel) |
| GPIO24 | 18 | Shutoff valve relay (closes valve when energized) |
| GPIO25 | 22 | Buzzer |
| GPIO5 | 29 | Status LED |
| GPIO6 | 31 | Manual re-open override button |

## Networking / Protocol

- No always-on web server required for the core safety loop (fail-safe by design — works even if networking is down).
- Telegram Bot API used for outbound alerts only (`.env` holds bot token + chat ID).
- Optional Flask REST endpoint `POST /api/reopen-valve` (token-authenticated) for remote re-open after a review, in addition to the physical button.

## Setup & Run

```bash
sudo raspi-config nonint do_spi 0
pip3 install -r requirements.txt
cp .env.example .env   # TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, API_TOKEN

python3 src/leak_guard.py       # core safety loop — flow, moisture, pressure, valve control
python3 src/api_server.py       # optional remote re-open endpoint, separate terminal
```

## Known Limitations / Production-Readiness Gaps

- The safety loop runs as a plain Python process — a production install should run it under `systemd` with `Restart=always` and ideally a hardware watchdog, since a crashed monitoring process means an undetected leak.
- Flow-based "abnormal duration" detection needs tuning per household (a long shower vs. a burst pipe both look like sustained flow at first) — start conservative and adjust `MAX_CONTINUOUS_FLOW_MINUTES`.
- Motorized valve actuators vary in signal requirements; confirm your valve's control interface matches the relay wiring documented here before installing on a live water line.

## Extension Ideas

- Add per-fixture flow correlation (time-of-day + duration heuristics) to auto-distinguish "shower" from "leak" without manual tuning.
- Integrate with the energy-monitoring project's InfluxDB instance for combined utility dashboards.
- Add a secondary battery-backed Pi Zero as a watchdog that pages you if the primary controller stops responding.
