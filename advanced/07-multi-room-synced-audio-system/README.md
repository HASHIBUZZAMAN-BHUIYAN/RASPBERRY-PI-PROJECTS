# Multi-Room Synced Audio System

A whole-house synchronized audio system: one Pi acts as the Snapcast server/hub streaming a single audio source (a local music library, a line-in source, or an internet radio stream) to Snapclient "satellite" Pis in different rooms, sample-accurately synced so the same song plays in lockstep across every room. Each satellite has a physical rotary encoder for local volume control and a small OLED showing the current track — and turning that knob actually talks back to the hub over the network to change that room's volume.

## Difficulty & Board

**Tier:** Advanced
**Board:** Raspberry Pi 5 (hub) + Raspberry Pi 4B+ (satellite nodes, one per room) — a genuinely multi-board setup. The hub does audio decoding/mixing and serves every satellite's stream, so it gets the more powerful Pi 5; each satellite just plays a synced audio stream and reads a rotary encoder, a light enough job that cheaper 4B+ boards keep a multi-room build affordable to scale to more rooms.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (hub, with microSD card, power supply) | 1 |
| Raspberry Pi 4B+ (satellite, with microSD card, power supply) | 1 per room |
| USB DAC or HAT audio output + powered speakers (per satellite) | 1 per room |
| Rotary encoder with push button (per satellite) | 1 per room |
| SSD1306 128x64 I2C OLED display (per satellite) | 1 per room |
| Network switch/Wi-Fi (all nodes on the same LAN) | — |

## Wiring / Connection Guide (per satellite Pi 4B+)

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | Rotary encoder CLK |
| GPIO27 | 13 | Rotary encoder DT |
| GPIO22 | 15 | Rotary encoder SW (push button) |
| GPIO2 (SDA) | 3 | OLED SDA |
| GPIO3 (SCL) | 5 | OLED SCL |
| 3.3V | 1 | Encoder VCC (if needed by your module), OLED VCC |
| GND | 6, 9 | Encoder GND, OLED GND |

(The hub Pi 5 needs no GPIO wiring — it just needs an audio source and
network connectivity.)

## How It Works

**Snapcast** is the core of the sync: the hub Pi 5 runs `snapserver`, which reads from an audio source (e.g. a local audio pipe fed by `librespot`/`mpd`, or line-in) and streams timestamped audio chunks to every connected `snapclient`, each of which buffers and plays them at a coordinated timestamp — this is what achieves sample-accurate playback sync across rooms even over imperfect Wi-Fi/Ethernet. On top of that stock Snapcast setup, `src/satellite_controller.py` runs on each satellite and adds *physical* control: turning the rotary encoder calls the hub's Snapserver **JSON-RPC control API** (`Client.SetVolume` for this satellite's specific client ID) over the network — so a genuinely different board (the satellite) is directly commanding the hub's mixing state, not just adjusting local playback volume. The push button toggles mute the same way, and the attached OLED polls `Server.GetStatus` periodically to show the current stream's group/track info and this room's current volume level.

## Setup & Run

```bash
# On the HUB (Pi 5):
sudo apt update
sudo apt install -y snapserver
# Configure /etc/snapserver.conf with your audio source, then:
sudo systemctl restart snapserver

# On each SATELLITE (Pi 4B+):
sudo apt update
sudo apt install -y snapclient python3-pip i2c-tools
sudo raspi-config nonint do_i2c 0
pip3 install -r requirements.txt

# Edit HUB_HOST and CLIENT_ID near the top of src/satellite_controller.py
# (find each client's ID from the hub via: snapclient --list or the web UI)
python3 src/satellite_controller.py
```

## Possible Extensions

- Add a "party mode" that groups/ungroups specific rooms into independent sync groups from a single control script.
- Add IR remote support per room as an alternative to the physical rotary encoder.
- Build a small phone-friendly web dashboard on the hub showing every room's current volume/mute state and letting you adjust them all from one screen.
