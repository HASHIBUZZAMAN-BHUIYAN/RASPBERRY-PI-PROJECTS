# Wiring Notes — LoRa Sensor Mesh Gateway

```
Raspberry Pi (gateway)          RFM95/96/97/98 LoRa Module
------------                    ----------------------------
3.3V   (pin 1)  ----------------> VIN
GND    (pin 6)  ----------------> GND
GPIO10 (pin 19) ----------------> MOSI
GPIO9  (pin 21) ----------------> MISO
GPIO11 (pin 23) ----------------> SCK
GPIO8  (pin 24) ----------------> CS / NSS
GPIO25 (pin 22) ----------------> RST

Raspberry Pi                    Status LED
------------                    -----------
GPIO17 (pin 11) ---[330R]-------> Anode (+), blinks per received packet
GND    (pin 6)  ------------------> Cathode (-)
```

Remote sensor nodes (separate boards, not wired to this Pi):
```
Remote MCU (e.g. Arduino Pro Mini / Pi Pico)   RFM95 module
---------------------------------------------  -------------
SPI MOSI/MISO/SCK/CS/RST -----------------------> matching RFM95 pins
Battery + sensor (e.g. DHT22) ------------------> per that board's own pinout
```

Notes:
- **RFM95 is 3.3V-only** — never connect it to a 5V rail.
- Match the LoRa frequency (`LORA_FREQUENCY_MHZ` in the script) to your
  region's legal ISM band: 915MHz in North America, 868MHz in most of
  Europe, 433MHz in parts of Asia — using the wrong band/module hardware
  variant will not work and may not be legal to transmit on.
- Use a proper antenna appropriate for your module's frequency; running
  the radio without an antenna can damage the transmitter.
- Remote nodes are a different board class by design (see README) —
  the wiring for those is specific to whichever low-power MCU you choose
  and is only sketched here at a high level.
