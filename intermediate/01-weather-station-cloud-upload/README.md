# Weather Station with Cloud Upload

A DHT22 (temperature/humidity) + BMP280 (barometric pressure) weather station that logs locally and pushes each reading to a cloud dashboard over MQTT.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 4B+ — an always-on outdoor/windowsill station that mostly sleeps between readings; the 4B+ is plenty and sips less power than a Pi 5 for a 24/7 install.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| DHT22 temperature/humidity sensor | 1 |
| BMP280 barometric pressure/altitude sensor (I2C) | 1 |
| 10 kΩ resistor (DHT22 data pull-up) | 1 |
| Breadboard | 1 |
| Jumper wires | ~8 |
| Wi-Fi network connection | — |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 3.3V | 1 | DHT22 VCC, BMP280 VIN |
| GND | 9 | DHT22 GND, BMP280 GND |
| GPIO4 | 7 | DHT22 DATA (with 10 kΩ pull-up to 3.3V) |
| GPIO2 (SDA) | 3 | BMP280 SDA |
| GPIO3 (SCL) | 5 | BMP280 SCL |

## How It Works

The BMP280 talks I2C (address `0x76` or `0x77`) for pressure and a secondary temperature reading, while the DHT22 is polled over its single-wire protocol for temperature and humidity. Every `READ_INTERVAL` seconds, the script reads both sensors, averages the two temperature sources, writes a row to a local CSV (so the station keeps a full history even if the network is down), and publishes a JSON payload (`temperature`, `humidity`, `pressure`, `timestamp`) to an MQTT broker topic. Any MQTT-compatible cloud dashboard (Home Assistant, Node-RED, a hosted broker + Grafana, etc.) can subscribe to that topic to visualize the data in near-real time. Publish failures are caught and logged rather than crashing the station — local logging always continues regardless of connectivity.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip libgpiod2 i2c-tools
sudo raspi-config nonint do_i2c 0   # enable I2C interface
pip3 install -r requirements.txt

# Edit MQTT_BROKER / MQTT_TOPIC near the top of src/weather_station.py first
python3 src/weather_station.py
```

## Possible Extensions

- Add a rain-gauge tipping-bucket sensor and wind vane for a full home weather station.
- Build a small Grafana dashboard against the MQTT-fed database for historical charts.
- Add solar-panel + battery power management for a fully off-grid outdoor install.
