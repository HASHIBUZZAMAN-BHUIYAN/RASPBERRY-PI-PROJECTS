# Home Automation Relay Dashboard

A Flask-based web dashboard (accessible from any phone/laptop on the home network) that toggles a 4-channel relay board controlling real household devices — lamps, a fan, etc. — with optional per-channel daily schedules, in the spirit of a lightweight Home Assistant.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 4B+ — a small always-on Flask server plus a handful of relay GPIO writes is a light, 24/7 workload well suited to the 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| 4-channel 5V relay module | 1 |
| Mains-rated lamp/fan/appliance sockets switched by the relay | up to 4 |
| Jumper wires | ~8 |
| Network connection (Wi-Fi or Ethernet) | — |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 5V | 2 | Relay module VCC |
| GND | 6 | Relay module GND |
| GPIO17 | 11 | Relay CH1 IN |
| GPIO27 | 13 | Relay CH2 IN |
| GPIO22 | 15 | Relay CH3 IN |
| GPIO5 | 29 | Relay CH4 IN |

Each relay's COM/NO terminals wire in series with the live wire of the
appliance it controls. **Mains-voltage wiring should only be done by
someone comfortable and safe working with household electricity.**

## How It Works

`src/app.py` is a small Flask application with two pieces of state: the live GPIO output for each relay channel, and an optional daily on/off schedule per channel (stored in-memory as a list of `HH:MM` times). A background thread checks the schedule once a minute and flips relays automatically; the web dashboard (`templates/index.html`) shows each channel's current state with a toggle button and lets you edit its schedule, calling back into small JSON API routes (`/api/toggle/<channel>`, `/api/schedule/<channel>`) via `fetch()`. Flask serves the whole thing on port 5000, reachable from any device on the same network.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/app.py
```

Then visit `http://<raspberry-pi-ip>:5000` from any browser on the same
network. Press `Ctrl+C` in the terminal to stop the server (all relays
are turned off on shutdown).

## Possible Extensions

- Add user authentication (Flask-Login) before exposing the dashboard beyond a trusted LAN.
- Integrate with Home Assistant over MQTT so these relays show up alongside other smart-home devices.
- Add energy-usage estimates per channel using a clamp current sensor (e.g. SCT-013) feeding into an ADC.
