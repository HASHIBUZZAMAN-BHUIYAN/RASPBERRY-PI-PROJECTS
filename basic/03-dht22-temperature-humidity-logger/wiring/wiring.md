# Wiring Notes — DHT22 Temperature & Humidity Logger

```
Raspberry Pi                     DHT22 (AM2302)
------------                     ---------------
3.3V  (pin 1) -------------------> VCC (pin 1)
GPIO4 (pin 7) -------------------> DATA (pin 2)
GND   (pin 9) -------------------> GND (pin 4)

                10k resistor bridges DATA <-> VCC
                (pull-up, required for reliable reads)
```

Notes:
- DHT22 modules bought on a small breakout PCB (3-pin, labeled +/out/-)
  already include the pull-up resistor — in that case just wire
  VCC/DATA/GND directly with no extra resistor needed.
- Bare 4-pin DHT22s (no breakout board) need the external 10 kΩ pull-up
  between DATA and VCC as shown above.
- Keep sensor wires under ~20cm for reliable single-wire timing; longer
  runs increase the chance of checksum failures.
