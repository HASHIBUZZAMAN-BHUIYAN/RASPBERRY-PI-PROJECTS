# Wiring Notes — Ultrasonic Parking Sensor

```
Raspberry Pi                      HC-SR04
------------                      -------
5V    (pin 2) --------------------> VCC
GND   (pin 6) --------------------> GND
GPIO23 (pin 16) -------------------> TRIG
GPIO24 (pin 18) --<--[1k]--+--[2k]--> GND   <-- voltage divider on ECHO
                            |
                            +-- to GPIO24 (pin 18)
      ECHO ---[1k]---o---[2k]---GND
                      |
                   GPIO24

Raspberry Pi                      LEDs / Buzzer
------------                      -------------
GPIO17 (pin 11) ---[330R]---------> Green LED anode
GPIO27 (pin 13) ---[330R]---------> Yellow LED anode
GPIO22 (pin 15) ---[330R]---------> Red LED anode
GPIO18 (pin 12) ------------------> Buzzer +
GND    (pin 6)  ------------------> All LED cathodes + buzzer -
```

Voltage divider detail (required — HC-SR04 ECHO is 5V, Pi GPIO is 3.3V max):
```
HC-SR04 ECHO ---[1k ohm]---+---[2k ohm]--- GND
                            |
                        GPIO24 (Pi)
```
This divides the 5V ECHO signal down to ~3.3V at the GPIO24 tap point.
TRIG can be driven directly from GPIO23 since the Pi only needs to send
(not receive) that signal.
