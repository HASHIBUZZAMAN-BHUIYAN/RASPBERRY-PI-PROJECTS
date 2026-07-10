# Raspberry Pi Projects

A collection of 25 Raspberry Pi hardware and software projects, spanning home automation, robotics, IoT/telemetry, sensors & monitoring, security, audio/visual, environmental, wearables, gaming, and industrial/utility builds — split across three difficulty tiers (basic, intermediate, advanced) and built on Raspberry Pi 4B+ and Raspberry Pi 5.

Each project folder contains its own `README.md` (difficulty, parts list, wiring diagram, how it works, setup instructions, and extension ideas), a `src/` folder with runnable Python code, a `wiring/` folder with pin-connection notes, and a `requirements.txt` where the project has Python dependencies beyond the standard library.

## Basic Tier

| Name | Board | Tier | Description | Link |
|---|---|---|---|---|
| LED Traffic Light Sequencer | Pi 4B+ | Basic | Cycles red/yellow/green LEDs through a traffic-light sequence with a pedestrian-request button. | [basic/01-led-traffic-light-sequencer](basic/01-led-traffic-light-sequencer) |
| PIR Motion-Activated Alarm | Pi 5 | Basic | Sounds a buzzer and lights an LED when a PIR sensor detects motion. | [basic/02-pir-motion-alarm](basic/02-pir-motion-alarm) |
| DHT22 Temperature & Humidity Logger | Pi 4B+ | Basic | Polls a DHT22 sensor and logs temperature/humidity readings to CSV. | [basic/03-dht22-temperature-humidity-logger](basic/03-dht22-temperature-humidity-logger) |
| Ultrasonic Parking Sensor | Pi 5 | Basic | HC-SR04 distance sensor drives a green/yellow/red LED + buzzer parking guide. | [basic/04-ultrasonic-parking-sensor](basic/04-ultrasonic-parking-sensor) |
| Smart Doorbell with Piezo Chime | Pi 4B+ | Basic | A button press plays a two-tone "ding-dong" chime and flashes an LED. | [basic/05-smart-doorbell-chime](basic/05-smart-doorbell-chime) |
| LDR Automatic Night Light | Pi 5 | Basic | Uses an LDR + RC charge-timing trick (no ADC needed) to auto-switch a relay-controlled lamp at dusk. | [basic/06-ldr-auto-night-light](basic/06-ldr-auto-night-light) |
| Servo-Controlled Pet Feeder Timer | Pi 5 | Basic | Dispenses food on a daily schedule (or on demand) via a servo-driven hopper gate. | [basic/07-servo-pet-feeder-timer](basic/07-servo-pet-feeder-timer) |
| Soil Moisture Plant Watering Alert | Pi 4B+ | Basic | Alerts with an LED + buzzer when a potted plant's soil dries out. | [basic/08-soil-moisture-plant-alert](basic/08-soil-moisture-plant-alert) |

## Intermediate Tier

| Name | Board | Tier | Description | Link |
|---|---|---|---|---|
| Weather Station with Cloud Upload | Pi 4B+ | Intermediate | DHT22 + BMP280 weather station that logs locally and publishes readings over MQTT. | [intermediate/01-weather-station-cloud-upload](intermediate/01-weather-station-cloud-upload) |
| Home Automation Relay Dashboard | Pi 4B+ | Intermediate | Flask web dashboard toggling and scheduling a 4-channel relay board. | [intermediate/02-home-automation-relay-dashboard](intermediate/02-home-automation-relay-dashboard) |
| RFID Door Access Control | Pi 5 | Intermediate | RC522 RFID reader checks card UIDs against an allow-list and actuates a servo door latch, with a logged audit trail. | [intermediate/03-rfid-door-access-control](intermediate/03-rfid-door-access-control) |
| Smart Mirror with Live Info | Pi 5 | Intermediate | Two-way-mirror display showing time/weather, with a PIR sensor to wake/blank the screen. | [intermediate/04-smart-mirror-live-info](intermediate/04-smart-mirror-live-info) |
| GPS Asset/Vehicle Tracker with Live Map | Pi 4B+ | Intermediate | NEO-6M GPS module feeds a live Leaflet.js map and CSV breadcrumb log over Flask. | [intermediate/05-gps-asset-tracker](intermediate/05-gps-asset-tracker) |
| Indoor Air Quality Monitor | Pi 4B+ | Intermediate | MQ135 gas sensor (via MCP3008 ADC) + DHT22 drive an OLED air-quality readout with buzzer alerts. | [intermediate/06-indoor-air-quality-monitor](intermediate/06-indoor-air-quality-monitor) |
| Wearable Fall-Detection Band | Pi 5 | Intermediate | MPU6050 accelerometer detects an impact-then-stillness fall pattern and raises a cancellable alarm. | [intermediate/07-wearable-fall-detection-band](intermediate/07-wearable-fall-detection-band) |
| Retro Game Emulation Station | Pi 5 | Intermediate | Arcade buttons wired to GPIO are mapped to keyboard input via `uinput` for RetroArch/EmulationStation. | [intermediate/08-retro-game-emulation-station](intermediate/08-retro-game-emulation-station) |
| Obstacle-Avoiding Robot Car | Pi 4B+ | Intermediate | Two-wheel-drive robot that reactively steers away from obstacles detected by an ultrasonic sensor. | [intermediate/09-obstacle-avoiding-robot-car](intermediate/09-obstacle-avoiding-robot-car) |
| Pi-hole Network Ad Blocker | Pi 4B+ | Intermediate | Network-wide DNS ad/tracker blocker, plus a companion script that logs daily blocking stats. | [intermediate/10-pi-hole-network-adblocker](intermediate/10-pi-hole-network-adblocker) |

## Advanced Tier

| Name | Board | Tier | Description | Link |
|---|---|---|---|---|
| AI Security Camera with Motion Alerts | Pi 5 | Advanced | PIR-triggered camera pipeline uses OpenCV motion + person detection to filter false alarms and push Telegram alerts with clips. | [advanced/01-ai-security-camera-motion-alerts](advanced/01-ai-security-camera-motion-alerts) |
| Local LLM Voice Assistant | Pi 5 | Advanced | Fully offline voice pipeline: Vosk speech-to-text, a locally hosted LLM via Ollama, offline text-to-speech, and GPIO smart-home commands. | [advanced/02-local-llm-voice-assistant](advanced/02-local-llm-voice-assistant) |
| ANPR License Plate Logger | Pi 5 | Advanced | OpenCV + Tesseract OCR license-plate gate system with a servo barrier and SQLite audit log. | [advanced/03-anpr-license-plate-logger](advanced/03-anpr-license-plate-logger) |
| LoRa Long-Range Sensor Mesh Gateway | Pi 4B+ (gateway) + remote sensor nodes | Advanced | Receives readings from battery-powered LoRa sensor nodes and bridges them to MQTT. | [advanced/04-lora-sensor-mesh-gateway](advanced/04-lora-sensor-mesh-gateway) |
| Pi Cluster Load-Balancing Demo | 4x Pi 4B+ (1 balancer + 3+ workers) | Advanced | A least-connections load balancer distributes CPU-heavy jobs across worker Pis, with per-worker "busy" LEDs. | [advanced/05-pi-cluster-load-balancer](advanced/05-pi-cluster-load-balancer) |
| Home NAS with Automated Backup | Pi 4B+ | Advanced | USB-drive network file share plus scheduled rsync backups and disk health/space monitoring with alerts. | [advanced/06-home-nas-automated-backup](advanced/06-home-nas-automated-backup) |
| Multi-Room Synced Audio System | Pi 5 (hub) + Pi 4B+ (satellites) | Advanced | Snapcast-based whole-house synced audio, with rotary-encoder satellites that control the hub's per-room volume over the network. | [advanced/07-multi-room-synced-audio-system](advanced/07-multi-room-synced-audio-system) |

## License

Licensed under the GNU General Public License v3.0 — see [LICENSE](LICENSE) for the full text.
