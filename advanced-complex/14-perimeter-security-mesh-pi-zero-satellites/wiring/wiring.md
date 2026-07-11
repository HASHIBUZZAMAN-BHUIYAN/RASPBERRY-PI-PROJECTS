# Wiring — Perimeter Security Mesh

## Hub Pi

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | Strobe light relay |
| GPIO27 | 13 | Siren relay |

## Each Pi Zero W Satellite

| Pi Zero W Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI port | — | Camera Module ribbon cable |
| GPIO4 | 7 | PIR sensor OUT |
| 5V / GND | 2 / 6 | PIR sensor VCC/GND |

Mount each satellite in a weatherproof enclosure with a clear camera window and a vented area for the PIR sensor.
