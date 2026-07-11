# Wiring — Local LLM Smart-Home Voice Hub

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO5 | 29 | Relay CH1 (demo: living room light) |
| GPIO6 | 31 | Relay CH2 (demo: kitchen light) |
| GPIO13 | 33 | Relay CH3 (demo: fan) |
| GPIO19 | 35 | Relay CH4 (spare / future device) |
| GPIO26 | 37 | Listening-status LED (+330 Ω to GND) |
| 5V / GND | 2 / 6 | Relay board VCC/GND |
| USB | — | Microphone, speaker |

Relay inputs are typically active-low — confirm your board's logic level and adjust `RELAY_ACTIVE_LOW` in `src/config.py` if needed.
