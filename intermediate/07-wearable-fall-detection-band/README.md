# Wearable Fall-Detection Band

A belt/armband-worn accelerometer that watches for the classic fall signature — a sharp impact spike followed by a period of stillness — and raises a local buzzer alarm (cancellable) before logging/escalating the event.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 5 — this repo is restricted to Pi 4B+/Pi 5, so a true pocket-sized wearable would more realistically use a Pi Zero 2 W; treat this build as a **bench prototype** of the sensing/detection logic (worn loosely via a belt pouch or armband strap) using the Pi 5 so the same code has headroom to grow into on-device ML fall-classification later, per the project brief's tier guidance to favor Pi 5 for anything with future compute growth.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply/power bank) | 1 |
| MPU6050 accelerometer + gyroscope module (I2C) | 1 |
| Active buzzer | 1 |
| Momentary push button (alarm cancel / "I'm OK") | 1 |
| Red LED | 1 |
| 330 Ω resistor | 1 |
| Breadboard + belt pouch or armband strap | 1 |
| Jumper wires | ~8 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 3.3V | 1 | MPU6050 VCC |
| GND | 6 | MPU6050 GND, buzzer –, LED cathode, button leg |
| GPIO2 (SDA) | 3 | MPU6050 SDA |
| GPIO3 (SCL) | 5 | MPU6050 SCL |
| GPIO18 | 12 | Buzzer + |
| GPIO27 | 13 | Red LED anode (through 330 Ω) |
| GPIO17 | 11 | Cancel button (internal pull-up, other leg to GND) |

## How It Works

The script polls the MPU6050 over I2C at a fairly high rate (~20Hz) and computes the magnitude of the 3-axis acceleration vector. Normal movement keeps this magnitude near 1g; a fall produces a brief, sharp spike well above 1g (the impact) — the script watches for this spike, then checks whether the wearer's orientation/motion stays unusually still for the next few seconds (consistent with lying down after a fall, as opposed to just sitting down hard in a chair). If both conditions are met, it enters an "ALARM PENDING" state: the LED flashes and the buzzer sounds, giving the wearer `CANCEL_WINDOW_SECONDS` to press the button and confirm they're fine. If the button isn't pressed in time, the script logs the fall event (timestamp) to `fall_log.csv`, which stands in for where a real notification (SMS/push alert to a caregiver) would be sent.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip i2c-tools
sudo raspi-config nonint do_i2c 0
pip3 install -r requirements.txt

python3 src/fall_detector.py
```

Verify the MPU6050 is detected with `sudo i2cdetect -y 1` (default address
`0x68`). Press `Ctrl+C` to exit.

## Possible Extensions

- Replace the simple threshold logic with a small trained ML classifier (falls vs. sitting/lying down quickly) for fewer false positives.
- Add a GSM/Wi-Fi push notification to a caregiver's phone instead of only a local buzzer.
- Add a heart-rate sensor (e.g. MAX30102) to include vitals in the alert.
