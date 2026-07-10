# Wiring Notes — Multi-Room Synced Audio System (per satellite)

```
Raspberry Pi (satellite)        Rotary Encoder (e.g. KY-040)
-------------------------       -----------------------------
GPIO17 (pin 11) ----------------> CLK
GPIO27 (pin 13) ----------------> DT
GPIO22 (pin 15) ----------------> SW (push button)
3.3V   (pin 1)  ----------------> + (if your module has one)
GND    (pin 9)  ----------------> GND

Raspberry Pi (satellite)        SSD1306 OLED (I2C)
-------------------------       -------------------
3.3V (pin 1) ---------------------> VCC
GPIO2/SDA (pin 3) ------------------> SDA
GPIO3/SCL (pin 5) ------------------> SCL
GND (pin 6) ---------------------> GND
```

Notes:
- This wiring applies to each **satellite** (Pi 4B+) node. The **hub**
  (Pi 5) needs no GPIO wiring — it only needs its audio source input
  and a network connection.
- The rotary encoder's CLK/DT/SW pins use the Pi's internal pull-ups
  (configured in software via `GPIO.PUD_UP`), so no external resistors
  are required.
- Audio output on each satellite goes through a USB DAC or audio HAT to
  powered speakers — not covered by GPIO wiring since it's a dedicated
  audio interface, not general-purpose pins.
- Confirm each satellite's OLED I2C address with `sudo i2cdetect -y 1`
  (commonly `0x3C`).
