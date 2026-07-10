# Wiring Notes — Home Automation Relay Dashboard

```
Raspberry Pi                    4-Channel Relay Module
------------                    -----------------------
5V     (pin 2)  ----------------> VCC
GND    (pin 6)  ----------------> GND
GPIO17 (pin 11) ----------------> IN1  (Channel 1 - e.g. Living Room Lamp)
GPIO27 (pin 13) ----------------> IN2  (Channel 2 - e.g. Fan)
GPIO22 (pin 15) ----------------> IN3  (Channel 3 - e.g. Porch Light)
GPIO5  (pin 29) ----------------> IN4  (Channel 4 - e.g. Aux Outlet)

Relay module (mains side, per channel)     Appliance
----------------------------------------   ---------
COM  --------------------------------------> Live wire (from wall socket)
NO   --------------------------------------> Live wire (to appliance plug)
```

Notes:
- Most low-cost 4-channel relay boards are **active-low** (driving IN
  LOW energizes the relay); the code sets `active_high=False` in
  `gpiozero.OutputDevice` to match. Check your board's datasheet/silkscreen
  if relays seem to behave backwards.
- **Mains safety:** only the relay module's low-voltage control side
  (VCC/GND/INx) connects to the Pi GPIO. The COM/NO/NC screw terminals
  switch mains voltage directly — use pre-made relay power strips/smart
  plug modules if you are not experienced with mains wiring.
- A 4-channel board can draw more current than a single GPIO pin sources
  safely if driven incorrectly; power the relay board's VCC from the
  Pi's 5V rail (not a GPIO pin) as shown.
