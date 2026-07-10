# LDR Automatic Night Light

Uses a single light-dependent resistor (LDR) to automatically switch a lamp on at dusk and off at dawn — no analog-to-digital converter chip required.

## Difficulty & Board

**Tier:** Basic
**Board:** Raspberry Pi 5.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| LDR (photoresistor) | 1 |
| 1 µF ceramic/electrolytic capacitor | 1 |
| 5V single-channel relay module | 1 |
| Lamp / lightbulb + mains socket adapter (switched by the relay) | 1 |
| Breadboard | 1 |
| Jumper wires | ~6 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO18 | 12 | Junction of LDR + capacitor (RC sensing node) |
| 3.3V | 1 | LDR other leg |
| GND | 6 | Capacitor other leg |
| GPIO23 | 16 | Relay module IN |
| 5V | 4 | Relay module VCC |
| GND | 9 | Relay module GND |

The relay's mains-side (COM/NO) terminals wire in series with the lamp's
live wire — **mains wiring should only be done by someone comfortable
and safe working with household voltage; use a pre-built relay/lamp
module if unsure.**

## How It Works

The Pi has no built-in ADC, so instead of reading the LDR's resistance directly, the script uses a classic **RC charge-timing trick**: it briefly drives the sensing GPIO pin LOW to fully discharge the capacitor, then switches the pin to an input and counts how many microseconds it takes for the capacitor (charging through the LDR) to read as HIGH. In bright light the LDR's resistance is low, so the capacitor charges fast (short count); in darkness the LDR's resistance is high, so it charges slowly (long count). The script compares this count against a calibrated darkness threshold and switches the relay (and therefore the lamp) on when it's dark, off when it's light, with a small hysteresis band to avoid flickering at the threshold.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/night_light.py
```

On first run, watch the printed charge-time values while covering/uncovering
the LDR to pick a good `DARK_THRESHOLD` for your specific components, then
adjust the constant near the top of the script. Press `Ctrl+C` to exit.

## Possible Extensions

- Add a manual override button to force the light on/off regardless of ambient light.
- Log dusk/dawn trigger times over weeks to see day-length changes across seasons.
- Swap the RC-timing trick for an MCP3008 ADC to get proper analog light-level readings.
