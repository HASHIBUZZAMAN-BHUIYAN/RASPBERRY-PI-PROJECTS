# RFID Door Access Control

Reads RFID key cards/fobs with an RC522 module, checks the card's UID against an authorized list, and drives a servo-actuated door latch — logging every attempt (granted or denied) with a timestamp.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 5 — SPI polling plus servo control has headroom on either board, but this project is grouped with the Pi 5 picks to balance the tier's board distribution.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (with microSD card, power supply) | 1 |
| MFRC522 RFID reader/writer module (SPI) | 1 |
| RFID key cards/fobs (13.56MHz, MIFARE) | 2+ |
| SG90 micro servo (door latch actuator) | 1 |
| Green LED | 1 |
| Red LED | 1 |
| 330 Ω resistor | 2 |
| Breadboard | 1 |
| Jumper wires | ~12 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 3.3V | 1 | RC522 3.3V |
| GND | 6 | RC522 GND, LED cathodes, servo ground |
| GPIO10 (MOSI) | 19 | RC522 MOSI |
| GPIO9 (MISO) | 21 | RC522 MISO |
| GPIO11 (SCLK) | 23 | RC522 SCK |
| GPIO8 (CE0) | 24 | RC522 SDA (SS) |
| GPIO25 | 22 | RC522 RST |
| GPIO18 | 12 | Servo signal (door latch) |
| 5V | 2 | Servo power |
| GPIO17 | 11 | Green LED (access granted) — through 330 Ω |
| GPIO27 | 13 | Red LED (access denied) — through 330 Ω |

## How It Works

The RC522 talks to the Pi over SPI; `mfrc522.SimpleMFRC522` handles the low-level anti-collision and card-select protocol and returns each scanned card's unique ID (UID) as an integer. The script keeps a small dictionary mapping authorized UIDs to holder names — on a scan, it checks membership: if authorized, the green LED lights, the servo rotates to an "unlocked" position for a few seconds then re-locks, and the event is logged; if not authorized, the red LED flashes and the attempt is logged as denied. All attempts (granted and denied) are appended to `access_log.csv` with a timestamp, UID, holder name (or "UNKNOWN"), and result, which is exactly the audit trail a real access-control system needs.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip python3-spidev
sudo raspi-config nonint do_spi 0   # enable SPI interface
pip3 install -r requirements.txt

python3 src/rfid_lock.py
```

Scan a new card once to see its UID printed to the console, then add it to
the `AUTHORIZED_CARDS` dictionary near the top of `src/rfid_lock.py`. Press
`Ctrl+C` to exit.

## Possible Extensions

- Move the authorized-card list into a small SQLite database with an admin CLI to add/remove cards without editing code.
- Add a numeric keypad as a second factor (PIN + card) for two-factor entry.
- Send a Telegram/push notification on every denied attempt for real-time security awareness.
