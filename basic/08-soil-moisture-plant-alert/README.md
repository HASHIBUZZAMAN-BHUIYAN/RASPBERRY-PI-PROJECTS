# Soil Moisture Plant Watering Alert

Watches a single soil-moisture probe and alerts with an LED + buzzer chirp when a potted plant's soil has dried out and needs watering.

## Difficulty & Board

**Tier:** Basic
**Board:** Raspberry Pi 4B+ — a low-frequency polling script with no display or networking; a good fit for the lighter-duty 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| Capacitive/resistive soil moisture sensor module (with digital "DO" output + onboard threshold potentiometer) | 1 |
| Red LED | 1 |
| 330 Ω resistor | 1 |
| Passive/active buzzer | 1 |
| Breadboard | 1 |
| Jumper wires | ~6 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 3.3V | 1 | Soil sensor VCC |
| GND | 6 | Soil sensor GND, LED cathode, buzzer – |
| GPIO17 | 11 | Soil sensor DO (digital out) |
| GPIO27 | 13 | LED anode (through 330 Ω resistor) |
| GPIO22 | 15 | Buzzer + |

## How It Works

This uses the sensor module's built-in comparator ("DO") output rather than
reading raw analog moisture (which would require an ADC chip) — the module's
onboard potentiometer sets a moisture threshold, and DO simply goes HIGH when
soil moisture is above that threshold and LOW when it's dry, making it a
single, simple digital GPIO input. The script polls that pin every few
minutes (soil moisture changes slowly, so fast polling is unnecessary and
wastes power); when it reads "dry" it lights the LED continuously and gives
a short buzzer chirp so it's noticeable without being annoying if you're
in the next room.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/soil_alert.py
```

Turn the sensor module's onboard potentiometer to calibrate the dry/wet
threshold for your specific soil and pot. Press `Ctrl+C` to exit.

## Possible Extensions

- Swap the digital sensor for an analog one read through an MCP3008 ADC to get a graduated moisture percentage instead of a binary dry/wet flag.
- Add a small submersible pump + relay to auto-water the plant instead of just alerting.
- Track daily min/max moisture per plant across a growing season to spot watering-schedule trends.
