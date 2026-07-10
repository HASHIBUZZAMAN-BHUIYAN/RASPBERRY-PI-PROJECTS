# Wiring Notes — LED Traffic Light Sequencer

```
Raspberry Pi                     Breadboard
------------                     ----------
GPIO17 (pin 11) ---[330R]------> Red LED anode (+)
GPIO27 (pin 13) ---[330R]------> Yellow LED anode (+)
GPIO22 (pin 15) ---[330R]------> Green LED anode (+)
GND    (pin 6)  ----------------> Common ground rail <- all 3 LED cathodes (-)

GPIO23 (pin 16) ----------------> Pedestrian button, leg A
GND    (pin 9)  ----------------> Pedestrian button, leg B
```

Notes:
- LEDs are current-limited with 330 Ω resistors on the anode side; do not
  omit these or you risk damaging the LEDs / GPIO pins.
- The pedestrian button uses the Pi's internal pull-up resistor (configured
  in software via `gpiozero.Button(23, pull_up=True)`), so no external
  pull-up/pull-down resistor is required — one leg to GPIO23, the other to GND.
- Double-check LED polarity: the longer leg (anode) goes toward the resistor/GPIO,
  the shorter leg (cathode) goes to the ground rail.
