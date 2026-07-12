# Wiring — Multi-Zone HVAC Balancer

## Pi Hub

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | Furnace/heat relay |
| GPIO27 | 13 | AC compressor relay |
| GPIO22 | 15 | Blower fan relay |

These relays should interface with your HVAC system's low-voltage (typically 24VAC) control board, not mains power directly — use relays/interposing modules rated and rules-compliant for HVAC control circuits.

## ESP32 Zone Clients (described, not built in this repo)

| ESP32 Pin (typical) | Connects To |
|---|---|
| GPIO4 (OneWire) | DS18B20 temperature sensor |
| PWM-capable GPIO | Damper servo signal |

See your ESP32 firmware project for exact pin assignments.
