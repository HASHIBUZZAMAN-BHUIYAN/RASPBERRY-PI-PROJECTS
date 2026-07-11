# Wiring — Energy Monitoring System

| Raspberry Pi Pin | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA1) | 3 | ADS1115 #1 & #2 SDA (shared bus) |
| GPIO3 (SCL1) | 5 | ADS1115 #1 & #2 SCL (shared bus) |
| 3.3V | 1 | ADS1115 #1/#2 VDD, ZMPT101B VCC |
| GND | 9 | ADS1115 #1/#2 GND, ZMPT101B GND, CT clamp burden resistor common |

ADS1115 #1 address `0x48` (ADDR→GND), ADS1115 #2 address `0x49` (ADDR→VDD) — both share the I2C bus.

| ADS1115 Channel | Connects To |
|---|---|
| #1 A0-A3 | CT clamps 1-4 (each through a 33 Ω burden resistor + 2.5V bias divider) |
| #2 A0-A3 | CT clamps 5-8 (each through a 33 Ω burden resistor + 2.5V bias divider) |
| Spare channel (or 3rd ADS1115) | ZMPT101B AC voltage reference output |

Each CT clamp burden resistor and bias network is required to keep the AC signal centered within the ADC's 0-3.3V input range — see `src/energy_sampler.py` header comments for the calibration constants this wiring assumes.
