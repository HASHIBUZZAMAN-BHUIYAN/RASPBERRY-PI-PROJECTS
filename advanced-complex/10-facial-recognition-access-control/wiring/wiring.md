# Wiring — Facial-Recognition Access Control

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI port | — | Camera Module ribbon cable |
| GPIO18 | 12 | Door strike relay (use a flyback-diode-protected relay module) |
| GPIO23 | 16 | Access-granted LED (green, +330 Ω to GND) |
| GPIO24 | 18 | Access-denied LED (red, +330 Ω to GND) |
| GPIO25 | 22 | Denied-access buzzer |
| GPIO4 | 7 | Request-to-exit button (pull-up, active-low), mounted inside the door |

The door strike should be wired through a relay rated for the strike's actual voltage/current — never drive it directly from a GPIO pin.
