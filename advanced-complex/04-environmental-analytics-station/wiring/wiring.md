# Wiring — Environmental Analytics Station

| Raspberry Pi Pin | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA1) | 3 | TCA9548A SDA |
| GPIO3 (SCL1) | 5 | TCA9548A SCL |
| 3.3V / GND | 1 / 9 | TCA9548A VCC/GND |
| GPIO14 (TXD) | 8 | PMS5003 RXD |
| GPIO15 (RXD) | 10 | PMS5003 TXD |
| GPIO27 | 13 | Alert LED (+330 Ω to GND) |
| GPIO10/9/11 (SPI0 MOSI/MISO/SCLK) | 19/21/23 | MCP3008 (noise sensor ADC) |
| GPIO8 (CE0) | 24 | MCP3008 CS |

| TCA9548A Channel | Sensor |
|---|---|
| CH0 | SCD41 (CO2) |
| CH1 | SGP40 (VOC) |
| CH2 | BME280 (temp/humidity/pressure) |
| CH3 | VEML6075 (UV index) |

All I2C sensors and the mux itself run at 3.3V — do not power any of them from 5V.
