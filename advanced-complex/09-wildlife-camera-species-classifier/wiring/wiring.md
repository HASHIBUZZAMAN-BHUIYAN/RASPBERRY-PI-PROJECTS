# Wiring — Wildlife Camera Species Classifier

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI port | — | Pi NoIR Camera Module ribbon cable |
| GPIO4 | 7 | PIR motion sensor OUT |
| 5V / GND | 2 / 6 | PIR sensor VCC/GND |
| GPIO17 | 11 | IR illuminator LED array (via NPN transistor switch, LEDs on their own supply) |
| GPIO27 | 13 | LDR one leg (other leg to 3.3V; GPIO measures RC discharge time to a capacitor to ground for day/night sensing — no ADC needed) |
| GPIO22 | 15 | Status LED (+330 Ω to GND) |

Use a weatherproof enclosure with a clear window for the camera/IR LEDs and a mesh vent for the PIR sensor if deploying outdoors.
