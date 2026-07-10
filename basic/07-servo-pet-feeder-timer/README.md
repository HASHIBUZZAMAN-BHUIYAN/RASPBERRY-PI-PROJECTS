# Servo-Controlled Pet Feeder Timer

A gravity-hopper pet feeder that rotates a servo-driven gate to dispense a portion of food at scheduled times each day, plus a manual "feed now" button.

## Difficulty & Board

**Tier:** Basic
**Board:** Raspberry Pi 5 — chosen simply to balance board usage across the basic tier; the workload here (one servo pulse a few times a day) is trivial for either Pi.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| SG90 (or MG90S) micro servo | 1 |
| 3D-printed or improvised hopper/gate mechanism attached to the servo horn | 1 |
| Momentary push button (manual feed trigger) | 1 |
| Breadboard | 1 |
| Jumper wires | ~5 |
| External 5V supply for the servo (recommended over powering from the Pi's 5V rail) | 1 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO18 | 12 | Servo signal wire (orange/yellow) |
| 5V (or external supply +) | 2 | Servo power wire (red) |
| GND | 6 | Servo ground wire (brown/black) — **common ground with the Pi even when externally powered** |
| GPIO17 | 11 | Manual feed button (other leg to GND, internal pull-up used) |

## How It Works

The script keeps a list of feeding times (`HH:MM` strings). Once a minute it checks the current time against that list; on a match (and only once per match, tracked with a `last_fed` guard so it doesn't refire for the whole minute) it sweeps the servo from its closed position to an open position and back, which briefly opens a gate and lets a portion of food fall through a hopper. The same "dispense" routine is wired to a push button for on-demand feeding between scheduled times.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/pet_feeder.py
```

Edit the `FEED_TIMES` list near the top of `src/pet_feeder.py` to match your
pet's schedule. Press `Ctrl+C` to exit.

## Possible Extensions

- Add a load cell under the food bowl to confirm food was actually dispensed (and detect an empty hopper).
- Log every feed event (scheduled or manual) with a timestamp to track consistency over time.
- Add a small speaker to play a "dinner bell" sound before each scheduled dispense so pets learn the routine.
