# Wiring Notes — AI Security Camera with Motion Alerts

```
Raspberry Pi                    Camera Module
------------                    --------------
CSI camera connector -----------> Camera ribbon cable (blue tab faces the Ethernet/USB side)

Raspberry Pi                    PIR Sensor
------------                    -----------
5V   (pin 2) --------------------> VCC
GND  (pin 6) --------------------> GND
GPIO4 (pin 7) --------------------> OUT

Raspberry Pi                    Status LED
------------                    -----------
GPIO17 (pin 11) ---[330R]--------> Anode (+)
GND    (pin 6)  ------------------> Cathode (-)
```

Notes:
- Seat the camera ribbon cable firmly in the CSI connector with the
  contacts facing the correct direction for your specific Pi model
  (check the silkscreen arrow near the connector).
- The PIR sensor acts purely as a low-power "wake" trigger so the
  camera + OpenCV pipeline isn't burning CPU checking every frame
  24/7 — mount it with a clear view of the same area the camera covers.
- The status LED gives a simple physical indicator that recording is
  active, useful for testing/debugging without watching a terminal.
