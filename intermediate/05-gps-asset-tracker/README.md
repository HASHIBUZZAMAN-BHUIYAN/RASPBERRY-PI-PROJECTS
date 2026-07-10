# GPS Asset/Vehicle Tracker with Live Map

Reads live position from a NEO-6M GPS module over UART, logs a breadcrumb trail to CSV, and serves a small live map (via a lightweight Flask + Leaflet.js page) showing the current and recent positions — handy for tracking a vehicle, boat, or any portable asset.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 4B+ — GPS parsing and serving a small map page is a light, low-power task well suited to an always-on 4B+ (e.g. mounted in a vehicle off a 12V-to-5V converter).

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| NEO-6M (or NEO-M8N) GPS module with UART interface | 1 |
| Jumper wires | 4 |
| Mobile/portable power source (for in-vehicle use) | 1 |
| Network connection (Wi-Fi hotspot / mobile router, for the live map view) | — |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 5V (or 3.3V, check your module) | 2 | GPS module VCC |
| GND | 6 | GPS module GND |
| GPIO14 (TXD) | 8 | GPS module RX |
| GPIO15 (RXD) | 10 | GPS module TX |

## How It Works

The Pi's hardware UART is disabled from the Linux serial console by default so it can be used freely for peripherals like this GPS module. A background thread continuously reads raw NMEA sentences from `/dev/serial0` and parses them with `pynmea2`; whenever a valid `GGA` (fix) sentence arrives, it updates a shared `latest_position` dict (lat, lon, altitude, satellite count, timestamp) and appends a breadcrumb row to `track_log.csv`. A small Flask app serves a Leaflet.js map page that polls a `/api/position` JSON endpoint every few seconds and re-centers a marker plus draws the recent breadcrumb trail — giving a live-updating map in any browser on the same network.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
sudo raspi-config nonint do_serial 0   # disable serial console, enable serial hardware
pip3 install -r requirements.txt

python3 src/gps_tracker.py
```

Then open `http://<raspberry-pi-ip>:5000` to view the live map. Note: GPS
modules need a clear sky view and can take 30-60+ seconds to get a first
fix ("cold start").

## Possible Extensions

- Add a SIM800L/SIM7600 cellular module to push position over the internet when off the home Wi-Fi network (true remote asset tracking).
- Add geofencing: alert when the tracked asset leaves a defined radius.
- Compute and display speed/heading between consecutive fixes.
