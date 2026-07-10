# Wiring Notes — Weather Station with Cloud Upload

```
Raspberry Pi                     DHT22
------------                     -----
3.3V  (pin 1) -------------------> VCC
GPIO4 (pin 7) -------------------> DATA (10k pull-up to 3.3V if not on a breakout board)
GND   (pin 9) -------------------> GND

Raspberry Pi                     BMP280 (I2C)
------------                     -------------
3.3V  (pin 1) -------------------> VIN
GPIO2 (pin 3, SDA) ----------------> SDA
GPIO3 (pin 5, SCL) ----------------> SCL
GND   (pin 9) -------------------> GND
```

Notes:
- Both sensors share the 3.3V and GND rails; only DHT22 needs its own
  dedicated GPIO data line, since BMP280 uses the Pi's shared I2C bus.
- Confirm the BMP280 is detected before running the script:
  `sudo i2cdetect -y 1` should show a device at `0x76` or `0x77`.
- If your BMP280 breakout has a `CSB`/`SDO` pin, tie `SDO` to GND for
  address `0x76` (the default this script assumes) or to VCC for `0x77`.
