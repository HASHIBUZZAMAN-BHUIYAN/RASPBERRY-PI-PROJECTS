# Wiring — CV Quality-Inspection Line

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI port | — | Camera Module ribbon cable |
| GPIO4 | 7 | IR break-beam receiver output |
| 5V / GND | 2 / 6 | Break-beam emitter + receiver power |
| GPIO18 (PWM0) | 12 | Reject-gate servo signal |
| 5V / GND | 4 / 14 | Servo power (use a separate 5V supply for the servo if drawing more than the Pi's 5V rail can spare) |
| GPIO23 | 16 | Pass LED (green, +330 Ω to GND) |
| GPIO24 | 18 | Reject LED (red, +330 Ω to GND) |
| GPIO25 | 22 | Conveyor motor relay (optional) |
