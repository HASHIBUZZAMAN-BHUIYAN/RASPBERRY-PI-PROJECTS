# Wiring Notes — Indoor Air Quality Monitor

```
Raspberry Pi                    MCP3008 ADC
------------                    ------------
3.3V   (pin 1)  ----------------> VDD, VREF
GND    (pin 6)  ----------------> AGND, DGND
GPIO11 (pin 23) ----------------> CLK
GPIO10 (pin 19) ----------------> DIN
GPIO9  (pin 21) ----------------> DOUT
GPIO8  (pin 24) ----------------> CS/SHDN

MCP3008 CH0 ------------------------> MQ135 AOUT
5V (pin 2) --------------------------> MQ135 VCC
GND (pin 6) --------------------------> MQ135 GND

Raspberry Pi                    DHT22
------------                    -----
3.3V  (pin 1) -------------------> VCC
GPIO4 (pin 7) -------------------> DATA (10k pull-up to 3.3V)
GND   (pin 9) -------------------> GND

Raspberry Pi                    SSD1306 OLED (I2C)
------------                    -------------------
3.3V (pin 1) ---------------------> VCC
GPIO2/SDA (pin 3) ------------------> SDA
GPIO3/SCL (pin 5) ------------------> SCL
GND (pin 9) ---------------------> GND

Raspberry Pi                    Buzzer
------------                    -------
GPIO18 (pin 12) ------------------> +
GND    (pin 14) ------------------> -
```

Notes:
- MQ135 modules typically need 5V for their internal heater element even
  though the analog output itself stays within a 0-3.3V-ish range at the
  ADC input — check your specific module's silkscreen/datasheet.
- Confirm the OLED's I2C address with `sudo i2cdetect -y 1` (commonly
  `0x3C`); adjust `adafruit_ssd1306.SSD1306_I2C(...)` if yours differs.
- MQ135 sensors have a noticeable warm-up drift; give them a few minutes
  (ideally longer, up to 24-48h for a first-ever calibration) before
  trusting absolute readings.
