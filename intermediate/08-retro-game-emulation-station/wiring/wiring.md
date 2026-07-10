# Wiring Notes — Retro Game Emulation Station

```
Raspberry Pi                    Arcade Buttons
------------                    ---------------
GPIO5  (pin 29) ----------------> Up
GPIO6  (pin 31) ----------------> Down
GPIO13 (pin 33) ----------------> Left
GPIO19 (pin 35) ----------------> Right
GPIO26 (pin 37) ----------------> A
GPIO16 (pin 36) ----------------> B
GPIO20 (pin 38) ----------------> Start
GPIO21 (pin 40) ----------------> Select
GND    (pin 39) ----------------> Common ground rail (all buttons' other leg)
```

Notes:
- Every button uses the Pi's internal pull-up resistor (configured in
  software via `gpiozero.Button(pin, pull_up=True)`), so no external
  resistors are needed — just each button's two legs to its GPIO pin
  and a shared ground rail.
- Standard arcade push buttons (the kind with quick-connect microswitch
  tabs) work well here; wire one microswitch terminal to GPIO, the other
  to the shared ground rail via a daisy-chained ground wire.
- Keep button wire runs reasonably short and consider using a ribbon
  cable/breakout board if mounting buttons in a separate cabinet panel
  from the Pi itself.
