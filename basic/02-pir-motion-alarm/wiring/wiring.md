# Wiring Notes — PIR Motion-Activated Alarm

```
Raspberry Pi                       PIR Sensor (HC-SR501)
------------                       ----------------------
5V   (pin 2)  --------------------> VCC
GND  (pin 6)  --------------------> GND
GPIO4 (pin 7) --------------------> OUT

Raspberry Pi                       Buzzer / LED
------------                       ------------
GPIO18 (pin 12) ---[100R]---------> Buzzer (+)
GND    (pin 6)  ------------------> Buzzer (-)
GPIO27 (pin 13) ---[330R]---------> LED anode (+)
GND    (pin 6)  ------------------> LED cathode (-)
```

Notes:
- The HC-SR501 has two onboard potentiometers: one sets sensitivity
  (detection range, ~3-7m) and the other sets the output "hold" time
  (how long OUT stays HIGH after motion, a few seconds to several minutes).
  Turn the hold-time pot fully counter-clockwise for the shortest, most
  responsive setting while testing.
- Some PIR modules have a jumper for "repeatable trigger" mode — set it
  so OUT stays HIGH continuously while motion is ongoing, rather than
  pulsing once.
- Give the sensor 30-60 seconds after power-up before trusting its output.
