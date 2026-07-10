# Wiring Notes — Smart Doorbell with Piezo Chime

```
Raspberry Pi                    Push Button
------------                    -----------
GPIO2 (pin 3)  -----------------> Leg A
GND   (pin 9)  -----------------> Leg B

Raspberry Pi                    Piezo Buzzer (passive/PWM type)
------------                    -------------------------------
GPIO18 (pin 12) ----------------> +
GND    (pin 6)  ----------------> -

Raspberry Pi                    LED
------------                    ---
GPIO17 (pin 11) ---[330R]-------> Anode (+)
GND    (pin 14) ----------------> Cathode (-)
```

Notes:
- Must be a **passive** piezo buzzer (no built-in oscillator) so the Pi's
  PWM signal can control its pitch. An active buzzer will only produce
  a single fixed tone (or none, depending on model) regardless of PWM.
- The button uses the Pi's internal pull-up resistor (set in software),
  so no external resistor is needed — one leg to GPIO2, the other to GND.
- For an outdoor button, use a weatherproof momentary switch and run a
  shielded/twisted pair back to the Pi to reduce electrical noise.
