# Wiring Notes — Wearable Fall-Detection Band

```
Raspberry Pi                    MPU6050 (I2C)
------------                    --------------
3.3V (pin 1) ----------------------> VCC
GPIO2/SDA (pin 3) --------------------> SDA
GPIO3/SCL (pin 5) --------------------> SCL
GND (pin 9) ----------------------> GND

Raspberry Pi                    Buzzer / LED / Button
------------                    ----------------------
GPIO18 (pin 12) --------------------> Buzzer +
GND    (pin 6)  --------------------> Buzzer -
GPIO27 (pin 13) ---[330R]-----------> LED anode
GND    (pin 14) --------------------> LED cathode
GPIO17 (pin 11) --------------------> Cancel button leg A
GND    (pin 9)  --------------------> Cancel button leg B
```

Notes:
- Confirm the MPU6050 is detected with `sudo i2cdetect -y 1` — it should
  show up at `0x68` (or `0x69` if its `AD0` pin is tied high).
- For an actual wearable enclosure, mount the MPU6050 rigidly against the
  body (a snug belt pouch or armband) — a loose sensor introduces noise
  that can trigger false impact readings.
- Bench-test note: since this build uses a full-size Pi (not a Pi Zero),
  treat the breadboard + Pi as a stationary "bench prototype" of the
  detection logic rather than a comfortable all-day wearable.
