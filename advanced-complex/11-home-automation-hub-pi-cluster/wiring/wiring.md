# Wiring — Home Automation Hub (Pi Cluster)

## Hub Pi
No GPIO wiring — network-only (MQTT broker + dashboard).

## Zigbee Bridge Pi
No GPIO wiring — Zigbee USB dongle plugs directly into a USB port.

## Relay Node Pi (one or more)

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO5 | 29 | Relay CH1 |
| GPIO6 | 31 | Relay CH2 |
| GPIO13 | 33 | Relay CH3 |
| GPIO19 | 35 | Relay CH4 |
| GPIO20 | 38 | CH1 status LED (+330 Ω to GND) |
| GPIO21 | 40 | CH2 status LED |
| GPIO22 | 15 | CH3 status LED |
| GPIO23 | 16 | CH4 status LED |

Each relay node's `.env` maps its four channels to logical device names (e.g. `hallway_light`, `bedroom_fan`) via `CHANNEL_DEVICE_MAP` in `src/pi-relay-node/config.py`.
