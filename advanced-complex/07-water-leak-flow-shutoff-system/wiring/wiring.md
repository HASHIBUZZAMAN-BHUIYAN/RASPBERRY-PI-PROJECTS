# Wiring — Water Leak & Flow Monitoring System

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO4 | 7 | Flow sensor pulse output (pull-up enabled in software) |
| GPIO17 | 11 | Moisture probe 1 (e.g. under kitchen sink) |
| GPIO27 | 13 | Moisture probe 2 (e.g. water heater pan) |
| GPIO22 | 15 | Moisture probe 3 (e.g. basement floor) |
| GPIO23 | 16 | Moisture probe 4 (e.g. washing machine hose) |
| GPIO10/9/11 (SPI0 MOSI/MISO/SCLK) | 19/21/23 | MCP3008 (pressure sensor channel) |
| GPIO8 (CE0) | 24 | MCP3008 CS |
| GPIO24 | 18 | Shutoff valve relay |
| GPIO25 | 22 | Buzzer |
| GPIO5 | 29 | Status LED |
| GPIO6 | 31 | Manual re-open override button (pull-up, active-low) |

The motorized valve actuator itself is powered from its own 12V/24V supply — the Pi only switches the relay coil, never the valve motor current directly.
