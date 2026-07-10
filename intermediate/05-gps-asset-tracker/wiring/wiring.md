# Wiring Notes — GPS Asset/Vehicle Tracker

```
Raspberry Pi                    NEO-6M GPS Module
------------                    ------------------
5V (or 3.3V*) (pin 2) ----------> VCC
GND           (pin 6) ----------> GND
GPIO14/TXD    (pin 8) ----------> RX
GPIO15/RXD    (pin 10) ---------> TX
```

Notes:
- \*Check your specific NEO-6M breakout board's voltage requirement —
  most common breakout modules include a regulator and accept 5V; bare
  NEO-6M modules are 3.3V-only. Feeding 5V to a bare 3.3V module will
  damage it.
- Cross the TX/RX lines: the GPS module's TX goes to the Pi's RX (GPIO15)
  and the GPS module's RX goes to the Pi's TX (GPIO14).
- The Pi's primary UART is used by the Linux serial console by default —
  disable that (keeping the UART hardware enabled) via
  `sudo raspi-config` -> Interface Options -> Serial Port -> login shell:
  No, hardware enabled: Yes.
- GPS modules need an unobstructed sky view; expect no fix indoors or
  under heavy cover, and a 30-60s "cold start" the first time after power-up.
