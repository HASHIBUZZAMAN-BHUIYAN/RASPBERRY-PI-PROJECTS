# Wiring Notes — RFID Door Access Control

```
Raspberry Pi                    MFRC522 RFID Reader
------------                    --------------------
3.3V   (pin 1)  ----------------> 3.3V
GND    (pin 6)  ----------------> GND
GPIO10 (pin 19) ----------------> MOSI
GPIO9  (pin 21) ----------------> MISO
GPIO11 (pin 23) ----------------> SCK
GPIO8  (pin 24) ----------------> SDA (SS)
GPIO25 (pin 22) ----------------> RST

Raspberry Pi                    Servo (latch) / LEDs
------------                    ---------------------
GPIO18 (pin 12) ----------------> Servo signal
5V     (pin 2)  ----------------> Servo power
GND    (pin 6)  ----------------> Servo ground
GPIO17 (pin 11) ---[330R]-------> Green LED anode
GPIO27 (pin 13) ---[330R]-------> Red LED anode
GND    (pin 6)  ----------------> Both LED cathodes
```

Notes:
- **Never power the RC522 from 5V** — it is a 3.3V-only module and will
  be damaged by 5V on VCC. Only its VCC is 3.3V; SPI lines are safely
  3.3V-logic already since the Pi drives them.
- Enable SPI first: `sudo raspi-config` -> Interface Options -> SPI -> Enable
  (or `sudo raspi-config nonint do_spi 0`).
- The servo should be powered from the Pi's 5V rail or an external 5V
  supply with a shared ground; a real door latch mechanism will need a
  stronger servo/solenoid than an SG90 for actual security use.
