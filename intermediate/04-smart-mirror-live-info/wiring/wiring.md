# Wiring Notes — Smart Mirror with Live Info

```
Raspberry Pi                      PIR Sensor
------------                      -----------
5V   (pin 2) ---------------------> VCC
GND  (pin 6) ---------------------> GND
GPIO4 (pin 7) ---------------------> OUT
```

The monitor/panel itself connects via HDMI (and its own mains power),
not GPIO — mount it flush behind the two-way mirror glass so only the
lit pixels are visible through the glass, with everything else reading
as a normal mirror.

Notes:
- Position the PIR sensor at the top or side edge of the frame, angled
  outward, so it reliably detects someone stepping in front of the mirror.
- Cut a small opening in the frame/mirror surround for the PIR sensor's
  dome, since it needs a direct line of sight (mirrored acrylic blocks IR).
