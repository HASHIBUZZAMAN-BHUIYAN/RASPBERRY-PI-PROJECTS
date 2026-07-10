# PIR Motion-Activated Alarm

A single PIR (passive infrared) motion sensor triggers an audible buzzer and a visual LED whenever movement is detected in a room or doorway.

## Difficulty & Board

**Tier:** Basic
**Board:** Raspberry Pi 5 — functionally this is identical on a 4B+, but it's included here to exercise the Pi 5 on a simple, cheap-to-build project so the repo doesn't cluster all Pi 5 builds in the advanced tier.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| HC-SR501 PIR motion sensor module | 1 |
| Active piezo buzzer | 1 |
| LED (5mm, red) | 1 |
| 330 Ω resistor | 1 |
| 100 Ω resistor | 1 |
| Breadboard | 1 |
| Jumper wires | ~8 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 5V | 2 | PIR sensor VCC |
| GND | 6 | PIR sensor GND, buzzer –, LED cathode |
| GPIO4 | 7 | PIR sensor OUT |
| GPIO18 | 12 | Buzzer + (through 100 Ω resistor) |
| GPIO27 | 13 | LED anode (through 330 Ω resistor) |

## How It Works

The HC-SR501 outputs a HIGH signal on its OUT pin whenever it detects infrared movement in its field of view, and holds that signal high for a configurable "hold time" (adjustable via the onboard potentiometer, typically a few seconds). The Python script polls this pin using `gpiozero.MotionSensor`, which exposes clean `when_motion` / `when_no_motion` callback hooks. On motion, it lights the LED and pulses the buzzer in a short beep pattern; when motion clears, both turn off. A short warm-up delay is included at startup because PIR sensors need a settling period (~30-60s) after power-up before their readings stabilize.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/motion_alarm.py
```

Give the sensor 30-60 seconds after power-up to stabilize before testing — early readings are unreliable. Press `Ctrl+C` to exit.

## Possible Extensions

- Send a push notification (e.g. via Pushbullet or Telegram bot) instead of/alongside the local buzzer.
- Add an arm/disarm keypad or button so the alarm only triggers when "armed."
- Log every trigger event with a timestamp to build an activity-pattern history.
