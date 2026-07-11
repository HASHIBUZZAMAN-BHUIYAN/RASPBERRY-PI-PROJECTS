# Wiring — Multi-Room Sensor Mesh

Pi hub: N/A — this is a network/MQTT aggregation point only, no GPIO wiring on the hub itself.

ESP32 client nodes (described conceptually, not built in this repo):

| ESP32 Pin (typical) | Connects To |
|---|---|
| GPIO4 (with 10k pull-up) | DHT22 data pin |
| GPIO13 | PIR sensor OUT |
| 3.3V / GND | DHT22 + PIR power |

See your ESP32 firmware project for exact pin assignments — this repo only documents the contract each node must publish (`sensors/<room>/state` JSON payload) so the Pi hub can consume it.
