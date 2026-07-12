# Wiring — Structural Vibration Monitoring Network

## Hub Pi

N/A — network/MQTT + SQLite + dashboard only, no GPIO wiring.

## Each Vibration Node Pi

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA1) | 3 | ADXL345 SDA |
| GPIO3 (SCL1) | 5 | ADXL345 SCL |
| 3.3V | 1 | ADXL345 VCC |
| GND | 9 | ADXL345 GND |

Mount the ADXL345 rigidly to the structure being monitored (screwed or bonded, not loosely taped) — a loose mount introduces its own vibration artifacts.
