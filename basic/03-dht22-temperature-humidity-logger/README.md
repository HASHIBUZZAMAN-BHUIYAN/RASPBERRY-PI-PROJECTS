# DHT22 Temperature & Humidity Logger

Reads temperature and humidity from a single DHT22 sensor at a fixed interval and appends each reading to a CSV file for later analysis.

## Difficulty & Board

**Tier:** Basic
**Board:** Raspberry Pi 4B+ — a simple polling sensor script with no display or networking load; a great fit for the more budget-friendly 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| DHT22 (AM2302) temperature/humidity sensor | 1 |
| 10 kΩ resistor (data-line pull-up) | 1 |
| Breadboard | 1 |
| Jumper wires | 3-4 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 3.3V | 1 | DHT22 VCC |
| GPIO4 | 7 | DHT22 DATA (with 10 kΩ pull-up to 3.3V) |
| GND | 9 | DHT22 GND |

## How It Works

The DHT22 communicates over a single-wire digital protocol (not analog), sending a timed pulse train that encodes 40 bits of humidity + temperature + checksum data. The `adafruit_dht` library handles the low-level bit-banging and timing for us. The script loops forever: it requests a reading, and because DHT sensors occasionally fail a read (the protocol is timing-sensitive), it retries once, then logs `timestamp, temperature_c, humidity_pct` to `readings.csv` and prints the same line to the console before sleeping for the configured interval.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip libgpiod2
pip3 install -r requirements.txt

python3 src/dht_logger.py
```

Readings are appended to `src/readings.csv` (created automatically on first run). Press `Ctrl+C` to stop logging.

## Possible Extensions

- Plot the CSV data with `matplotlib` to visualize daily temperature/humidity trends.
- Add a rolling average and flag readings that deviate sharply (sensor glitch detection).
- Push each reading to an MQTT broker instead of (or alongside) the CSV file.
