# Wiring Notes — ANPR License Plate Logger

```
Raspberry Pi                    Camera Module
------------                    --------------
CSI camera connector -----------> Camera ribbon cable

Raspberry Pi                    Barrier Servo
------------                    --------------
GPIO18 (pin 12) ----------------> Signal
5V     (pin 2)  ----------------> Power
GND    (pin 6)  ----------------> Ground

Raspberry Pi                    Status LEDs
------------                    ------------
GPIO17 (pin 11) ---[330R]-------> Green LED anode (access granted)
GPIO27 (pin 13) ---[330R]-------> Red LED anode (access denied)
GND    (pin 6)  ------------------> Both LED cathodes
```

Notes:
- Mount the camera with a clear, perpendicular view of approaching
  vehicles' plates — steep angles hurt OCR accuracy significantly.
- A real gate/barrier arm needs far more torque than an SG90 micro
  servo; use the servo signal here to drive a relay-controlled gate
  motor/actuator instead for anything beyond a small demo barrier.
- For outdoor use, house the Pi and camera in a weatherproof enclosure
  with a clear window over the lens.
