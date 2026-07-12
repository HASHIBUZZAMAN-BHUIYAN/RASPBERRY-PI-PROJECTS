# Wiring — Solar MPPT Monitoring Cluster

Pi hub: N/A — network/MQTT + InfluxDB + dashboard only, no GPIO wiring.

ESP32 string-monitor clients (described, not built in this repo):

| ESP32 Pin (typical) | Connects To |
|---|---|
| GPIO21 (SDA) / GPIO22 (SCL) | INA219 current/voltage sensor |
| INA219 VIN+/VIN- | In series with the solar string's positive lead, before the MPPT charge controller |

See your ESP32 firmware project for exact pin assignments and INA219 shunt-resistor calibration for your expected current range.
