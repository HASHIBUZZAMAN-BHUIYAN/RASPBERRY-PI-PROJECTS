# Retro Game Emulation Station

Turns a Pi + TV into a RetroPie/EmulationStation-style retro console, with a bank of real arcade buttons wired to GPIO and mapped to keyboard input via a small Python daemon — so RetroArch/EmulationStation see a standard keyboard "controller" with no extra USB encoder hardware needed.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 5 — running multiple emulator cores (especially anything past SNES-era, e.g. PS1/N64) benefits noticeably from the Pi 5's faster CPU/GPU over the 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| Arcade push buttons (Up/Down/Left/Right/A/B/Start/Select) | 8 |
| Arcade cabinet / handheld enclosure (optional) | 1 |
| HDMI display | 1 |
| Jumper wires | ~9 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO5 | 29 | Up button |
| GPIO6 | 31 | Down button |
| GPIO13 | 33 | Left button |
| GPIO19 | 35 | Right button |
| GPIO26 | 37 | "A" button |
| GPIO16 | 36 | "B" button |
| GPIO20 | 38 | Start button |
| GPIO21 | 40 | Select button |
| GND | 39 (or any GND) | Common ground for all buttons |

All buttons are wired the same way: one leg to its GPIO pin, the other
leg to a shared GND rail. Internal pull-ups are used in software, so no
external resistors are required.

## How It Works

RetroArch/EmulationStation are configured (as with any keyboard) to
respond to standard key presses. `src/gpio_controller.py` uses
`gpiozero.Button` to watch each arcade button (with internal pull-ups
and debouncing) and, on press/release, emits the corresponding key event
through `python-uinput`'s virtual keyboard device — so from the emulator's
point of view, arcade button presses are indistinguishable from a real
keyboard. The script runs as a lightweight background daemon alongside
EmulationStation, translating physical button presses to arrow keys +
Z/X/Enter/Right-Shift (EmulationStation's default keyboard bindings).

## Setup & Run

```bash
# Install RetroPie or EmulationStation-DE separately following their
# own install docs -- this project only covers the GPIO controller layer.
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

sudo python3 src/gpio_controller.py   # uinput device creation needs root
```

Run this at boot (e.g. via a systemd service) alongside your emulator
front-end so the controller is always live. Press `Ctrl+C` to stop.

## Possible Extensions

- Wire a second 8-button set for 2-player local co-op/versus games.
- Add a rotary encoder as a volume knob and a physical power/shutdown button.
- Swap the keyboard-emulation approach for a true `uinput` gamepad (joystick) device for emulators that prefer native controller input.
