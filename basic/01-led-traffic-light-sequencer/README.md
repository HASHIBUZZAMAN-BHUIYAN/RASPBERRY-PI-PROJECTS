# LED Traffic Light Sequencer

A classic red-yellow-green traffic light controller with an optional pedestrian crossing button, built entirely from discrete LEDs.

## Difficulty & Board

**Tier:** Basic
**Board:** Raspberry Pi 4B+ — this project is pure low-speed GPIO switching, so it runs identically on any Pi; the 4B+ keeps the more powerful (and pricier) Pi 5 free for compute-heavy projects elsewhere in this repo.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| Red LED (5mm) | 1 |
| Yellow LED (5mm) | 1 |
| Green LED (5mm) | 1 |
| 330 Ω resistor | 3 |
| Momentary push button | 1 |
| 10 kΩ resistor (pedestrian button pull-down, optional if using internal pull-down) | 1 |
| Breadboard | 1 |
| Jumper wires | ~10 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | Red LED anode (through 330 Ω resistor) |
| GPIO27 | 13 | Yellow LED anode (through 330 Ω resistor) |
| GPIO22 | 15 | Green LED anode (through 330 Ω resistor) |
| GPIO23 | 16 | Pedestrian button (other leg to GND, internal pull-up used) |
| GND | 6, 9, 14 (any) | LED cathodes (common rail) + button leg |

All three LED cathodes tie into a shared ground rail on the breadboard, which connects back to any Pi GND pin.

## How It Works

The script cycles the three LEDs through the standard traffic-light sequence (Green → Yellow → Red → back to Green) using `time.sleep()` for timing. A background thread watches the pedestrian button; when pressed during the green phase, it sets a flag that shortens the current green phase so the light changes to red sooner, simulating a real pedestrian-crossing request. `gpiozero`'s `LED` and `Button` classes abstract the raw GPIO calls, and a `try/finally` block guarantees all LEDs turn off cleanly on `Ctrl+C`.

## Setup & Run

```bash
# On the Raspberry Pi
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/traffic_light.py
```

Press `Ctrl+C` to stop; all LEDs are turned off automatically.

## Possible Extensions

- Add a second LED trio for a perpendicular road and coordinate the two so they're never both green.
- Drive a small 7-segment display as a pedestrian countdown timer.
- Log every state change with a timestamp to a CSV file to analyze light-cycle timing over a day.
