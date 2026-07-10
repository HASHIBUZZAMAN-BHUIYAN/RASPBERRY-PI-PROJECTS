# Indoor Air Quality Monitor

Combines an MQ135 gas sensor (via an MCP3008 ADC), a DHT22 for temperature/humidity context, and a small SSD1306 OLED display to give a live, glanceable indoor air-quality readout with a buzzer alert when air quality drops.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 4B+ — a small always-on sensor + display combo with no heavy processing; well suited to the 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| MQ135 air quality (CO2/NH3/benzene) gas sensor module | 1 |
| MCP3008 8-channel SPI ADC | 1 |
| DHT22 temperature/humidity sensor | 1 |
| SSD1306 128x64 I2C OLED display | 1 |
| Active buzzer | 1 |
| 10 kΩ resistor (DHT22 pull-up) | 1 |
| Breadboard | 1 |
| Jumper wires | ~16 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 3.3V | 1 | MCP3008 VDD/VREF, DHT22 VCC, OLED VCC |
| GND | 6 | MCP3008 AGND/DGND, DHT22 GND, OLED GND, buzzer – |
| GPIO11 (SCLK) | 23 | MCP3008 CLK |
| GPIO10 (MOSI) | 19 | MCP3008 DIN |
| GPIO9 (MISO) | 21 | MCP3008 DOUT |
| GPIO8 (CE0) | 24 | MCP3008 CS/SHDN |
| — | — | MQ135 AOUT -> MCP3008 CH0 |
| 5V | 2 | MQ135 VCC (most modules need 5V for the heater element) |
| GPIO4 | 7 | DHT22 DATA (10 kΩ pull-up to 3.3V) |
| GPIO2 (SDA) | 3 | OLED SDA |
| GPIO3 (SCL) | 5 | OLED SCL |
| GPIO18 | 12 | Buzzer + |

## How It Works

The MQ135 outputs an analog voltage proportional to gas concentration, so it's read through channel 0 of an MCP3008 ADC over SPI (the Pi has no native analog input). The DHT22 supplies temperature/humidity for context, since gas-sensor readings drift with both. Every few seconds the script reads all three, converts the raw ADC value to a rough 0-100 "air quality index" (calibrated against a clean-air baseline captured at startup), and draws temperature, humidity, and the AQI to the OLED using `adafruit_ssd1306` + `PIL`. If the AQI crosses into the "poor" band, the buzzer chirps periodically until air quality recovers.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip libgpiod2 i2c-tools
sudo raspi-config nonint do_spi 0
sudo raspi-config nonint do_i2c 0
pip3 install -r requirements.txt

python3 src/air_quality_monitor.py
```

Let the MQ135 warm up for a few minutes on first power-up (its heating
element needs to stabilize) before trusting readings. Press `Ctrl+C` to exit.

## Possible Extensions

- Add a PMS5003 particulate matter sensor for PM2.5/PM10 alongside the gas readings.
- Log AQI history to a local database and expose a small web chart.
- Trigger a connected exhaust fan (via relay) automatically when AQI crosses a threshold.
