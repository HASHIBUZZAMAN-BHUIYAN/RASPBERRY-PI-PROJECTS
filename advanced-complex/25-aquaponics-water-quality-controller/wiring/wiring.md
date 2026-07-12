# Wiring — Aquaponics Water Quality Controller

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA1) | 3 | ADS1115 SDA |
| GPIO3 (SCL1) | 5 | ADS1115 SCL |
| 3.3V / GND | 1 / 9 | ADS1115 VDD/GND |
| GPIO4 | 7 | DS18B20 water temperature probe (4.7kΩ pull-up to 3.3V) |
| GPIO17 | 11 | pH-up dosing pump relay |
| GPIO27 | 13 | pH-down dosing pump relay |
| GPIO22 | 15 | Aerator relay |
| GPIO23 | 16 | Alert LED (+330 Ω to GND) |
| GPIO24 | 18 | Alert buzzer |

| ADS1115 Channel | Connects To |
|---|---|
| A0 | pH sensor analog output |
| A1 | Dissolved-oxygen sensor analog output |
| A2 | TDS/EC sensor analog output |

Keep dosing-pump wiring and any mains-powered relays well clear of the water; use waterproof-rated probes and enclosures throughout.
