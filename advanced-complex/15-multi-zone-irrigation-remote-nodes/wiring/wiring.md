# Wiring — Multi-Zone Irrigation Controller

## Pi Hub

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO5 | 29 | Zone 1 valve relay |
| GPIO6 | 31 | Zone 2 valve relay |
| GPIO13 | 33 | Zone 3 valve relay |
| GPIO19 | 35 | Zone 4 valve relay |
| GPIO26 | 37 | Rain sensor (digital, optional local override) |

Add more relay channels/GPIO pins for additional zones beyond 4 (extend `ZONE_RELAY_PINS` in `src/pi-hub/config.py`).

## ESP32 Zone Nodes (described, not built in this repo)

| ESP32 Pin (typical) | Connects To |
|---|---|
| ADC1_CH0 (GPIO36) | Capacitive soil moisture probe analog output |
| 3.3V / GND | Probe power |

See your ESP32 firmware project for exact pin assignments and deep-sleep wake-timer configuration.
