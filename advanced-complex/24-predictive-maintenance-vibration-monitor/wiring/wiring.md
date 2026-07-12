# Wiring — Predictive Maintenance Vibration Monitor

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA1) | 3 | ADXL345 SDA, ADS1115 SDA (shared bus) |
| GPIO3 (SCL1) | 5 | ADXL345 SCL, ADS1115 SCL (shared bus) |
| 3.3V | 1 | ADXL345 VCC, ADS1115 VDD |
| GND | 9 | ADXL345 GND, ADS1115 GND, DS18B20 GND |
| GPIO4 | 7 | DS18B20 data (4.7kΩ pull-up to 3.3V) |
| ADS1115 A0 | — | SCT-013 clamp-on current sensor (through burden resistor + bias network, same technique as project 02) |

Mount the ADXL345 rigidly on the machine's bearing housing (screwed, not adhesive-taped) for meaningful vibration data; clamp the SCT-013 around one motor supply line (not both, to read single-conductor current).
