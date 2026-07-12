# Wiring — Cold-Chain Compliance Logger

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO4 | 7 | DS18B20 data (all probes in parallel on one 1-Wire bus) |
| 3.3V | 1 | DS18B20 VDD + 4.7kΩ pull-up resistor (between data and 3.3V) |
| GND | 9 | DS18B20 GND (all probes) |
| GPIO17 | 11 | Local alert buzzer |
| GPIO27 | 13 | Local alert LED (+330 Ω to GND) |

Each DS18B20 has a unique factory-programmed 64-bit ID, so any number of probes can share the same GPIO4 data line — identify each physical probe's ID during setup and map it to a unit name in `src/config.py`.
