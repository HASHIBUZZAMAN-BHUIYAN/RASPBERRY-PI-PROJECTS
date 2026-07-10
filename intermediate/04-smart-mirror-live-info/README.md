# Smart Mirror with Live Info

Turns a monitor mounted behind a two-way acrylic mirror into a "magic mirror" showing the time, date, and live weather — and uses a PIR sensor so the display only lights up when someone is actually standing in front of it.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 5 — driving a full-screen GUI plus periodic network calls benefits from the Pi 5's faster CPU/GPU for smoother rendering than a 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| Monitor or LCD panel (mounted behind the mirror glass) | 1 |
| Two-way acrylic mirror sheet | 1 |
| PIR motion sensor | 1 |
| Wooden/3D-printed frame to hold glass + panel + Pi | 1 |
| Jumper wires | 3 |
| Wi-Fi network connection | — |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 5V | 2 | PIR sensor VCC |
| GND | 6 | PIR sensor GND |
| GPIO4 | 7 | PIR sensor OUT |

(Display connects via HDMI, not GPIO.)

## How It Works

`src/smart_mirror.py` is a full-screen Tkinter application showing a large clock, the date, and a periodically refreshed weather summary (temperature + condition) fetched from a weather API. Behind the scenes, a `gpiozero.MotionSensor` watches the PIR sensor: while no one is present the script calls `xset dpms force off` to blank the monitor (saving the panel's lifespan and avoiding a glowing mirror in a dark room), and turns it back on the moment motion is detected. Weather data is fetched on its own timer independent of the UI refresh so a slow/failed API call never freezes the clock.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip python3-tk x11-xserver-utils
pip3 install -r requirements.txt

# Edit WEATHER_API_KEY and WEATHER_CITY near the top of src/smart_mirror.py first
python3 src/smart_mirror.py
```

Run this from the Pi's desktop session (it needs a display). To auto-start
on boot, add it to the desktop autostart or a systemd user service.

## Possible Extensions

- Add calendar/agenda integration (Google Calendar API) alongside the weather panel.
- Add voice control ("mirror, what's the weather") using a USB microphone and a speech-to-text library.
- Swap the PIR sensor for a camera + simple face-presence check to also personalize the greeting per household member.
