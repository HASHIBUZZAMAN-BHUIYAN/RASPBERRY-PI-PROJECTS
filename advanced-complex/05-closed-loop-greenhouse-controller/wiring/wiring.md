# Wiring — Closed-Loop Greenhouse Controller

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO4 | 7 | DHT22 zone 1 data |
| GPIO17 | 11 | DHT22 zone 2 data |
| GPIO27 | 13 | DHT22 zone 3 data |
| GPIO2 (SDA) / GPIO3 (SCL) | 3 / 5 | BH1750 light sensor |
| GPIO10/9/11 (SPI0 MOSI/MISO/SCLK) | 19/21/23 | MCP3008 (soil moisture ADC) |
| GPIO8 (CE0) | 24 | MCP3008 CS |
| GPIO5 | 29 | Relay CH1 — heater |
| GPIO6 | 31 | Relay CH2 — exhaust fan |
| GPIO13 | 33 | Relay CH3 — humidifier |
| GPIO19 | 35 | Relay CH4 — grow-lights |
| GPIO20 / GPIO21 / GPIO22 / GPIO23 | 38 / 40 / 15 / 16 | Actuator status LEDs (heater/fan/humidifier/lights) |

MCP3008 channels 0-2 carry the three soil-moisture probes. Heater and humidifier relay outputs should be rated for the actual appliance current — do not drive mains loads directly from the relay board's signal contacts without appropriately rated relays/contactors.
