# Wiring Notes — Soil Moisture Plant Watering Alert

```
Raspberry Pi                    Soil Moisture Sensor Module
------------                    ----------------------------
3.3V  (pin 1) -------------------> VCC
GND   (pin 6) -------------------> GND
GPIO17 (pin 11) ------------------> DO (digital output)

Raspberry Pi                    LED / Buzzer
------------                    ------------
GPIO27 (pin 13) ---[330R]--------> LED anode (+)
GND    (pin 6)  ------------------> LED cathode (-)
GPIO22 (pin 15) ------------------> Buzzer (+)
GND    (pin 6)  ------------------> Buzzer (-)
```

Notes:
- Only insert the sensor's probe portion into the soil — keep the small
  circuit board itself above soil level to avoid corrosion.
- Capacitive sensors are preferred over cheaper resistive ones: resistive
  probes corrode within weeks of constant soil contact from electrolysis.
- The onboard potentiometer on the sensor board sets the dry/wet threshold
  for the DO pin — turn it while the probe is in soil of known moisture to
  calibrate.
