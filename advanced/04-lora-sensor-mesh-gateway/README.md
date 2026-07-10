# LoRa Long-Range Sensor Mesh Gateway

A Pi-based LoRa gateway that receives sensor readings (temperature, battery voltage, etc.) wirelessly from multiple low-power remote nodes scattered around a property — each up to a kilometer or more away — and bridges them onto the home network over MQTT. This is a genuinely multi-board project: the gateway is one Pi, and each remote sensor node is its own separate low-power board.

## Difficulty & Board

**Tier:** Advanced
**Board:** Raspberry Pi 4B+ (gateway) — the gateway just needs to sit and listen on LoRa + relay to MQTT 24/7, a light always-on workload well matched to the 4B+. **Remote sensor nodes** are intentionally a *different, cheaper* board class (e.g. an Arduino Pro Mini or Pi Pico + RFM95 breakout, battery powered) since running a full Linux Pi at every sensor location in a mesh would be wasteful — this project only covers the gateway side in detail, with node firmware described at a high level.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) — the gateway | 1 |
| RFM95/96/97/98 LoRa radio module (915MHz/868MHz per your region) | 1 |
| Status LED | 1 |
| 330 Ω resistor | 1 |
| Remote sensor nodes (separate low-power MCU + RFM95 + battery, one per monitored location) | 2+ |
| Jumper wires | ~8 |

## Wiring / Connection Guide (Gateway Pi)

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| 3.3V | 1 | RFM95 VIN |
| GND | 6 | RFM95 GND, LED cathode |
| GPIO10 (MOSI) | 19 | RFM95 MOSI |
| GPIO9 (MISO) | 21 | RFM95 MISO |
| GPIO11 (SCLK) | 23 | RFM95 SCK |
| GPIO8 (CE0) | 24 | RFM95 CS/NSS |
| GPIO25 | 22 | RFM95 RST |
| GPIO17 | 11 | Status LED (blinks on each received packet) — through 330 Ω |

Remote nodes wire their own RFM95 module to their MCU's SPI pins per that
board's pinout — outside the scope of this Pi-focused wiring table.

## How It Works

Each remote node wakes periodically (e.g. every few minutes, sleeping between to save battery), reads its local sensors, and transmits a small packet over LoRa (`"node_id,temperature,battery_v"`) using the long-range, low-bitrate LoRa radio protocol — chosen specifically because it reaches hundreds of meters to kilometers through walls/foliage on tiny power draw, unlike Wi-Fi. The gateway Pi runs `adafruit_rfm9x` to continuously listen on the same frequency/sync settings; on each received packet it blinks the status LED, parses the CSV payload, and republishes it as JSON to an MQTT topic namespaced by node ID (`sensors/lora/<node_id>`), so any MQTT-aware dashboard or automation (Home Assistant, Node-RED, etc.) can consume readings from every node in the mesh through one place. All received packets are also appended to a local CSV for a permanent record even if MQTT is briefly unavailable.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
sudo raspi-config nonint do_spi 0
pip3 install -r requirements.txt

# Edit MQTT_BROKER and LORA_FREQUENCY_MHZ near the top of the script first
python3 src/lora_gateway.py
```

## Possible Extensions

- Add downlink support so the gateway can send configuration/commands back to nodes (e.g. adjust reporting interval).
- Add a simple time-division scheme so many nodes can share the same frequency without collisions as the mesh grows.
- Log received signal strength (RSSI) per node over time to spot nodes with a marginal/failing link before they go fully offline.
