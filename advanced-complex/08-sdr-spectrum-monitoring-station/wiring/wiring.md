# Wiring — SDR Spectrum Monitoring Station

N/A for the core function — this is a software-defined-radio project; the RTL-SDR dongle connects via USB and the antenna connects to the dongle's SMA/MCX connector directly. No GPIO wiring is required.

Optional activity indicator:

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| USB | — | RTL-SDR dongle |
| GPIO17 | 11 | Activity status LED (+330 Ω to GND), lit while a detection event is active |
