# Wiring — Distributed Sensor Hub

## Pi Hub

N/A for sensors — network-only for the ESP32 path, plus one USB port occupied by the Arduino's serial connection.

## ESP32 Node

| ESP32 Pin (typical) | Connects To |
|---|---|
| GPIO4 (with 10k pull-up to 3.3V) | DHT22 data pin |
| 3.3V / GND | DHT22 power |

## Arduino Uno Node

| Arduino Pin | Connects To |
|---|---|
| A0 | LM35 analog output (center pin) |
| 5V | LM35 VCC (left pin, facing flat side) |
| GND | LM35 GND (right pin) |
| USB | Pi hub USB port (serial bridge transport — also powers the Arduino) |
