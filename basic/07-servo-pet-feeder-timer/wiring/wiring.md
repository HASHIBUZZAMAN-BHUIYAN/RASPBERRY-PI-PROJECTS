# Wiring Notes — Servo-Controlled Pet Feeder Timer

```
Raspberry Pi                    Servo (SG90/MG90S)
------------                    -------------------
GPIO18 (pin 12) ----------------> Signal (orange/yellow)
5V*    (pin 2)  ----------------> Power (red)
GND    (pin 6)  ----------------> Ground (brown/black)

Raspberry Pi                    Manual Feed Button
------------                    -------------------
GPIO17 (pin 11) ----------------> Leg A
GND    (pin 14) ----------------> Leg B
```

Notes:
- \*It's best practice to power the servo from a separate regulated 5V
  supply (or a few AA batteries through a UBEC) rather than the Pi's own
  5V rail, especially if the servo stalls under load — a stalling servo
  can draw enough current to brown out the Pi. **Always tie the servo's
  ground to the Pi's ground** even when using an external supply, so the
  PWM signal has a common reference.
- The button uses the Pi's internal pull-up (set in software) — one leg
  to GPIO17, the other to GND, no external resistor needed.
- Mount the servo horn to a simple laser-cut or 3D-printed gate that
  blocks/unblocks a hopper opening as it rotates between 0 deg (closed)
  and 90 deg (open).
