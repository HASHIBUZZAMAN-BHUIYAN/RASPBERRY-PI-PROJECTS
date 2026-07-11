# Multi-Sensor Environmental Analytics Station

A single Pi aggregates eight+ environmental sensors (CO2, VOC, PM2.5/PM10 particulate, UV index, noise, temperature/humidity/pressure) over a multiplexed I2C bus, stores everything as a time series, and serves a web dashboard with live readings, historical graphs, and threshold-based anomaly alerts.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 4B+ — mostly I/O-bound polling; a 4B+ handles the sensor bus, SQLite writes, and Flask dashboard comfortably.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| TCA9548A I2C multiplexer (8 channels) | 1 |
| SCD41 CO2 sensor (I2C) | 1 |
| SGP40 VOC sensor (I2C) | 1 |
| PMS5003 particulate sensor (UART, not muxed) | 1 |
| BME280 temp/humidity/pressure (I2C) | 1 |
| VEML6075 UV index sensor (I2C) | 1 |
| MEMS microphone (I2S or analog via MCP3008, for noise dB) | 1 |
| Status/alert LED | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: the TCA9548A multiplexer lets five I2C sensors that would otherwise collide on address share one bus (each on its own mux channel); a polling loop cycles through mux channels reading each sensor, plus a separate UART reader thread for the PMS5003 particulate sensor and an analog reader thread for the noise sensor; every reading is written to SQLite with a timestamp; a Flask dashboard renders live gauges plus Chart.js historical graphs, and a background thread checks each metric against configurable thresholds to trigger an LED + log alert.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA) / GPIO3 (SCL) | 3 / 5 | TCA9548A SDA/SCL |
| TCA9548A CH0 | — | SCD41 (CO2) |
| TCA9548A CH1 | — | SGP40 (VOC) |
| TCA9548A CH2 | — | BME280 (temp/humidity/pressure) |
| TCA9548A CH3 | — | VEML6075 (UV index) |
| GPIO14 (TXD) / GPIO15 (RXD) | 8 / 10 | PMS5003 particulate sensor (UART) |
| GPIO27 | 13 | Alert status LED (+330 Ω to GND) |
| MCP3008 CH0 (SPI) | — | Noise sensor analog output |

## Networking / Protocol

- Flask dashboard on `http://<pi-ip>:5000`.
- `GET /api/latest` — most recent reading from every sensor.
- `GET /api/history?metric=&hours=` — time-series data for graphing.
- `GET /api/alerts` — active/recent threshold breaches.

## Setup & Run

```bash
sudo apt install -y python3-pip i2c-tools
sudo raspi-config nonint do_i2c 0     # enable I2C
sudo raspi-config nonint do_serial 2  # enable UART, disable serial console
pip3 install -r requirements.txt
python3 src/sensor_poller.py          # polling + storage loop
python3 src/dashboard_app.py          # web dashboard, separate terminal
```

## Known Limitations / Production-Readiness Gaps

- PM sensor UART and I2C mux polling are on independent timers — readings are near-simultaneous but not hardware-synchronized to the same instant.
- No calibration routine for VOC/CO2 sensors — factory defaults only; industrial deployments should periodically calibrate against a reference.
- SQLite is fine at this scale (8 sensors, 1 reading/10s) but would need migrating to InfluxDB/TimescaleDB for multi-station deployments.

## Extension Ideas

- Add an outdoor sibling station and compare indoor/outdoor air quality on the same dashboard.
- Correlate CO2 spikes with occupancy (add a PIR sensor) to recommend ventilation timing.
- Export daily air-quality summary reports and push to a Slack/Discord webhook.
