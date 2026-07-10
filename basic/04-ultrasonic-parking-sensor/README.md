# Ultrasonic Parking Sensor

A garage/driveway parking assistant that measures distance with a single HC-SR04 ultrasonic sensor and gives graduated LED + buzzer feedback as a car gets closer to the wall.

## Difficulty & Board

**Tier:** Basic
**Board:** Raspberry Pi 5 — included on the newer board simply to spread projects across both boards; the workload (one ultrasonic ping a few times per second) is trivial for either.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| HC-SR04 ultrasonic distance sensor | 1 |
| Green LED | 1 |
| Yellow LED | 1 |
| Red LED | 1 |
| 330 Ω resistor | 3 |
| 1 kΩ resistor | 1 |
| 2 kΩ resistor | 1 |
| Active buzzer | 1 |
| Breadboard | 1 |
| Jumper wires | ~12 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 5V | 2 | HC-SR04 VCC |
| GND | 6 | HC-SR04 GND, LED cathodes, buzzer – |
| GPIO23 | 16 | HC-SR04 TRIG |
| GPIO24 | 18 | HC-SR04 ECHO **(via voltage divider, see below)** |
| GPIO17 | 11 | Green LED (far / safe) — through 330 Ω |
| GPIO27 | 13 | Yellow LED (caution) — through 330 Ω |
| GPIO22 | 15 | Red LED (stop) — through 330 Ω |
| GPIO18 | 12 | Buzzer + |

**Important:** the HC-SR04's ECHO pin outputs 5V, but Pi GPIO inputs are
3.3V-only. Build a voltage divider with a 1 kΩ resistor between ECHO and
GPIO24, and a 2 kΩ resistor between GPIO24 and GND, to step the 5V signal
down to a safe ~3.3V before it reaches the Pi.

## How It Works

The script pulses TRIG high for 10 microseconds, then measures how long ECHO stays high — that time, divided by two (round trip) and multiplied by the speed of sound, gives the distance to the nearest object. Based on distance thresholds the script lights one of three LEDs (green = clear, yellow = caution, red = stop) and, once within the "stop" zone, pulses the buzzer with increasing frequency the closer the object gets — mimicking a real car parking sensor.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/parking_sensor.py
```

Press `Ctrl+C` to exit; all outputs are turned off on shutdown.

## Possible Extensions

- Replace the LED bar with a small numeric display showing distance in cm.
- Add a second HC-SR04 for the other side of the garage / a second parking bay.
- Log the closest-approach distance per parking session to see how consistently you park.
