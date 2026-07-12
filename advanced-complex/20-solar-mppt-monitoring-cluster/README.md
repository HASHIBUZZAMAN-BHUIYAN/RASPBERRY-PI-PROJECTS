# Distributed Solar Power Monitoring & MPPT Efficiency Cluster

A Pi hub aggregates per-string voltage/current telemetry pushed from remote ESP32 monitor nodes clipped onto each solar panel string's MPPT charge controller, computing per-string efficiency and total system output, storing everything as a time series with a Grafana-style dashboard and low-efficiency alerts (e.g. a shaded or failing panel string).

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board — Pi hub + generic client nodes)
**Boards:**
- **Pi hub (Pi 4B+)** — this repo's lead device: MQTT broker, InfluxDB time-series storage, efficiency analytics, Grafana-style dashboard, alerting.
- **ESP32 string-monitor clients (x3-6, generic, described only)** — each reads its solar string's voltage/current via an INA219 sensor and publishes to MQTT every 10-30 seconds. Not coded in this repo — see note below.

> As with projects 12/15/19, the ESP32 firmware is described, not built, in this repo. Only the Pi-side hub is implemented here.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| USB SSD (InfluxDB storage growth) | 1 |
| ESP32 + INA219 current/voltage sensor (per solar string, client, described only) | 3-6 |

## Architecture

See [architecture.md](architecture.md). Data flow: each string-monitor node publishes `{"voltage_v": .., "current_a": ..}` to `solar/<string_id>/telemetry` every 10-30 seconds; the hub's aggregator computes instantaneous power (W) per string, writes it to InfluxDB, and maintains a rolling expected-output curve per string (based on time-of-day, since output should roughly track a bell curve through daylight hours); a string producing significantly less than its own historical expectation for that time of day (accounting for cloud-driven whole-system dips by comparing against the *fleet's* relative drop, not an absolute threshold) is flagged as a possible fault (shading, connector corrosion, panel failure); a Grafana-style dashboard (built with Flask + Chart.js here to avoid an extra Grafana dependency, though a real Grafana instance works identically against the same InfluxDB bucket) shows live and historical per-string and total output.

## Wiring / Connection Guide

Pi hub: N/A — network/MQTT + InfluxDB + dashboard only.

ESP32 string-monitor clients (described, not built in this repo): INA219 connects over I2C to the ESP32; INA219's VIN+/VIN- sit in series with the solar string's output to the charge controller.

## Networking / Protocol

- Mosquitto broker on the hub, port 1883.
- Topic scheme: `solar/<string_id>/telemetry` (client -> hub).
- InfluxDB on `localhost:8086` (bucket `solar`).
- Flask dashboard on `http://<hub-ip>:5000`.

## Setup & Deployment (in order)

```bash
# 1. Hub Pi
sudo apt install -y mosquitto mosquitto-clients
sudo cp src/pi-hub/mosquitto.conf /etc/mosquitto/conf.d/solar.conf
sudo systemctl restart mosquitto
# install InfluxDB 2.x (see project 02's README for the same steps)
pip3 install -r requirements.txt
cp src/pi-hub/.env.example src/pi-hub/.env   # set INFLUX_TOKEN, MQTT creds

python3 src/pi-hub/solar_aggregator.py   # MQTT subscriber + InfluxDB writer + efficiency check
python3 src/pi-hub/dashboard_app.py      # dashboard, separate terminal

# 2. Each ESP32 string-monitor node: flash with firmware that reads its
#    INA219 and publishes to solar/<string_id>/telemetry every 10-30s
#    (build/flash this in your ESP32 project repo — not included here)
```

## Known Limitations / Production-Readiness Gaps

- ESP32 firmware is described, not included — see the note above.
- The "expected output curve" baseline is a simple rolling time-of-day average, not a proper solar-position/irradiance model — works reasonably for fault *detection* (relative dips) but isn't a precise efficiency benchmark.
- No inverter-side (AC output) monitoring in this build — this covers the DC string side only, up to the charge controller.

## Extension Ideas

- Add an irradiance sensor to normalize expected output for actual weather conditions rather than only time-of-day.
- Correlate flagged low-efficiency strings with the energy-monitoring project (02) for a full production + consumption view.
- Add inverter/battery-bank telemetry for a complete off-grid/hybrid system dashboard.
