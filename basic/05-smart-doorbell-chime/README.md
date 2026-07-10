# Smart Doorbell with Piezo Chime

A push-button doorbell that plays a two-tone "ding-dong" chime through a passive piezo buzzer and flashes an LED, instead of a single flat beep.

## Difficulty & Board

**Tier:** Basic
**Board:** Raspberry Pi 4B+ — a button-triggered script with no networking or heavy processing; ideal for the lighter-duty 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| Momentary push button (weatherproof if mounted outdoors) | 1 |
| Passive piezo buzzer (PWM-tone capable) | 1 |
| LED | 1 |
| 330 Ω resistor | 1 |
| Breadboard | 1 |
| Jumper wires | ~6 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO2 | 3 | Push button (other leg to GND, internal pull-up used) |
| GND | 9 | Push button return |
| GPIO18 | 12 | Piezo buzzer + (PWM tone output) |
| GND | 6 | Piezo buzzer – |
| GPIO17 | 11 | LED anode (through 330 Ω resistor) |
| GND | 14 | LED cathode |

## How It Works

The button is read with `gpiozero.Button`, using the Pi's internal pull-up so pressing the button pulls the pin to GND (no external resistor needed). On each press, the script drives GPIO18 with two short PWM tones at different frequencies (a higher "ding" followed by a lower "dong") using `RPi.GPIO`'s software PWM, producing an actual doorbell-like melody rather than a flat buzzer tone. The LED flashes in sync with the chime as a visual indicator (useful for hearing-impaired residents or a noisy environment). A debounce delay prevents a single physical press from re-triggering multiple chimes.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/doorbell.py
```

Press the button to hear the chime. Press `Ctrl+C` to exit.

## Possible Extensions

- Add a second button profile with a different melody for "front door" vs "back door."
- Send a phone notification (Pushbullet/Telegram) each time the bell rings, with a timestamp.
- Add an RGB LED and cycle its color per ring to indicate ring count/history at a glance.
