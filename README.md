# Raspberry Pi Projects

A collection of 50 Raspberry Pi hardware and software projects, spanning home automation, robotics, IoT/telemetry, sensors & monitoring, security, audio/visual, environmental, wearables, gaming, and industrial/utility builds — split across four difficulty tiers (basic, intermediate, advanced, advanced-complex) and built on Raspberry Pi 4B+ and Raspberry Pi 5.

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

## Advanced-Complex Tier

25 portfolio/production-grade projects: single-board deep builds (01-10), multi-board systems where this repo's Pi(s) are the hub/lead (11-20), and 5 full flagship builds (21-25). Each project folder additionally includes an `architecture.md` (system diagram, data flow, component roles) alongside the standard `README.md`/`src/`/`wiring/`/`requirements.txt`, and a `dashboard/` folder where the project has a web UI.

| Name | Board(s) | One-liner | Link |
|---|---|---|---|
| Multi-Camera NVR with Motion-Triggered Clip Storage | Pi 5 | Concurrent per-camera capture/motion threads save timestamped clips and serve a Flask review UI. | [advanced-complex/01-multi-camera-nvr-motion-review](advanced-complex/01-multi-camera-nvr-motion-review) |
| Real-Time Energy Monitor (CT Clamps + InfluxDB + Grafana) | Pi 4B+ | 8-circuit CT-clamp power monitoring via dual ADS1115 ADCs, InfluxDB storage, Grafana dashboard, threshold alerts. | [advanced-complex/02-energy-monitoring-ct-clamps-grafana](advanced-complex/02-energy-monitoring-ct-clamps-grafana) |
| Local LLM Smart-Home Voice Hub | Pi 5 | Offline wake-word + Vosk STT + local LLM intent parsing drives GPIO/MQTT actions with a full audit-log dashboard. | [advanced-complex/03-local-llm-smart-home-voice-hub](advanced-complex/03-local-llm-smart-home-voice-hub) |
| Multi-Sensor Environmental Analytics Station | Pi 4B+ | 8+ air-quality/UV/noise sensors multiplexed via TCA9548A, time-series logging, live dashboard with anomaly alerts. | [advanced-complex/04-environmental-analytics-station](advanced-complex/04-environmental-analytics-station) |
| Closed-Loop Greenhouse Climate Controller | Pi 4B+ | PID temperature control plus humidity/light hysteresis across a multi-actuator relay bank, with a token-auth REST override API. | [advanced-complex/05-closed-loop-greenhouse-controller](advanced-complex/05-closed-loop-greenhouse-controller) |
| Computer-Vision Quality-Inspection Line | Pi 5 | Break-beam-triggered TFLite defect classification drives a reject servo, with a yield-rate dashboard. | [advanced-complex/06-cv-quality-inspection-line](advanced-complex/06-cv-quality-inspection-line) |
| Water Leak & Flow Monitoring with Auto-Shutoff | Pi 4B+ | Interrupt-driven flow counting + moisture sensing auto-closes a motorized valve on leak/sustained-flow detection. | [advanced-complex/07-water-leak-flow-shutoff-system](advanced-complex/07-water-leak-flow-shutoff-system) |
| SDR Spectrum Monitoring Station | Pi 5 | RTL-SDR real-time FFT waterfall with noise-floor-relative signal detection, streamed live over WebSocket. | [advanced-complex/08-sdr-spectrum-monitoring-station](advanced-complex/08-sdr-spectrum-monitoring-station) |
| Autonomous Wildlife Camera with Species Classification | Pi 5 | PIR-triggered burst capture, day/night IR handling, on-device TFLite species ID, sighting-tally dashboard. | [advanced-complex/09-wildlife-camera-species-classifier](advanced-complex/09-wildlife-camera-species-classifier) |
| Facial-Recognition Smart Access Control | Pi 5 | Face-embedding door access with SQLCipher-encrypted, token-authenticated audit logging. | [advanced-complex/10-facial-recognition-access-control](advanced-complex/10-facial-recognition-access-control) |
| Full Home Automation Hub | 3x Pi (hub + Zigbee bridge + relay node(s)) | MQTT broker + rules engine + historical dashboard coordinating a Zigbee bridge Pi and relay-node Pi(s). | [advanced-complex/11-home-automation-hub-pi-cluster](advanced-complex/11-home-automation-hub-pi-cluster) |
| Multi-Room Sensor Mesh with MQTT Dashboard | Pi 4B+ (hub) + ESP32 client nodes | Pi hub aggregates retained-MQTT readings from ESP32 room sensors with dead-node and out-of-range alerting. | [advanced-complex/12-multi-room-sensor-mesh-mqtt-dashboard](advanced-complex/12-multi-room-sensor-mesh-mqtt-dashboard) |
| Distributed License-Plate Recognition Pipeline | Pi 5 (coordinator) + Pi 4B+ workers | Coordinator dispatches plate-crop OCR jobs across a worker-Pi cluster over a REST job queue. | [advanced-complex/13-distributed-anpr-pi-cluster](advanced-complex/13-distributed-anpr-pi-cluster) |
| Autonomous Perimeter Security Mesh | Pi 5 (hub) + Pi Zero W satellites | Hub correlates multi-satellite PIR+camera events (or a HOG person-check) before escalating strobe/siren. | [advanced-complex/14-perimeter-security-mesh-pi-zero-satellites](advanced-complex/14-perimeter-security-mesh-pi-zero-satellites) |
| Multi-Zone Irrigation Controller | Pi 4B+ (hub) + ESP32 soil-sensor nodes | Closed-loop per-zone watering from remote soil-moisture nodes, with weather-API rain-skip logic. | [advanced-complex/15-multi-zone-irrigation-remote-nodes](advanced-complex/15-multi-zone-irrigation-remote-nodes) |
| Distributed Structural Vibration Monitoring Network | Pi 4B+ (hub) + Pi Zero 2 W nodes | On-device FFT feature extraction per node, streaming baseline-deviation detection on the hub. | [advanced-complex/16-structural-vibration-monitoring-network](advanced-complex/16-structural-vibration-monitoring-network) |
| Multi-Pi Robotics Swarm Coordinator | Pi 4B+ (hub) + Pi Zero 2 W rovers | REST task-queue coordination of dead-reckoning rovers with fleet-health monitoring and task reassignment. | [advanced-complex/17-robotics-swarm-coordinator](advanced-complex/17-robotics-swarm-coordinator) |
| Home Network Security Monitoring Mesh | Pi 5 (hub) + Pi tap nodes | MQTT-over-TLS tap nodes run traffic heuristics; hub correlates cross-segment findings for lateral-movement detection. | [advanced-complex/18-network-security-monitoring-mesh](advanced-complex/18-network-security-monitoring-mesh) |
| Multi-Zone HVAC Balancer | Pi 4B+ (hub) + ESP32 zone clients | Per-zone PID damper control plus central-equipment short-cycle-protected aggregation. | [advanced-complex/19-hvac-zone-balancer-mqtt](advanced-complex/19-hvac-zone-balancer-mqtt) |
| Distributed Solar Power Monitoring & MPPT Cluster | Pi 4B+ (hub) + ESP32 string-monitor nodes | Per-string InfluxDB power logging with fleet-relative efficiency-drop fault detection. | [advanced-complex/20-solar-mppt-monitoring-cluster](advanced-complex/20-solar-mppt-monitoring-cluster) |
| Distributed Sensor Hub with Token-Authenticated REST API | Pi (hub) + ESP32 node + Arduino node | **Flagship.** FastAPI + bearer-token auth aggregates an ESP32 node (direct Wi-Fi POST) and an Arduino node (USB-serial relayed through a bridge script). | [advanced-complex/21-distributed-sensor-hub-rest-api](advanced-complex/21-distributed-sensor-hub-rest-api) |
| Building Occupancy & Space-Utilization Analytics Platform | Pi 5 | **Flagship.** Multi-camera TFLite person counting + dwell tracking, InfluxDB, REST API, live occupancy heatmap. | [advanced-complex/22-building-occupancy-analytics-platform](advanced-complex/22-building-occupancy-analytics-platform) |
| Cold-Chain Temperature Compliance Logger | Pi 4B+ | **Flagship.** Multi-probe 1-Wire logging to a tamper-evident hash-chained audit database with chain-verification + CSV export API. | [advanced-complex/23-cold-chain-compliance-logger](advanced-complex/23-cold-chain-compliance-logger) |
| Predictive Maintenance Monitor for Rotating Machinery | Pi 5 | **Flagship.** FFT vibration + current + temperature features feed a scikit-learn IsolationForest for anomaly-based maintenance ticketing. | [advanced-complex/24-predictive-maintenance-vibration-monitor](advanced-complex/24-predictive-maintenance-vibration-monitor) |
| Aquaponics Closed-Loop Water Quality Controller | Pi 4B+ | **Flagship.** Rate-limited pH dosing + DO-threshold aeration with temperature-compensated sensing and sustained-alert webhooks. | [advanced-complex/25-aquaponics-water-quality-controller](advanced-complex/25-aquaponics-water-quality-controller) |

### Related Cross-Repo Projects

- A Pi 5 also hosts the live dashboard for [ESP32-S3 Camera Object Counter with MQTT Dashboard](../ESP32-PROJECTS/advanced-complex/21-camera-object-counter-mqtt-dashboard/README.md) (lead project in ESP32-PROJECTS).
- A Pi also serves as the ground-station receiver for [Xavier NX Drone Companion Computer with Ground-Station Telemetry](../JETSON-PROJECTS/advanced-complex/21-drone-tracker-ground-station/README.md) (lead project in JETSON-PROJECTS).

## License

Licensed under the GNU General Public License v3.0 — see [LICENSE](LICENSE) for the full text.
