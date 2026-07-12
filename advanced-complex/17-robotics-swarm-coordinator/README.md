# Multi-Pi Robotics Swarm Coordinator

A hub Pi assigns waypoint-based tasks to a small fleet of independent two-wheel-drive Pi rovers over Wi-Fi, tracks each rover's reported position/battery/status on a live map dashboard, and reassigns tasks if a rover goes unresponsive — a simplified swarm-robotics coordination system built entirely from Raspberry Pis.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board, Pi cluster)
**Boards:**
- **Hub Pi (Pi 4B+)** — this repo's lead device: task assignment, fleet-health monitoring, live map dashboard.
- **Rover Pi nodes (Pi Zero 2 W, x2-4)** — each drives a two-wheel-drive chassis via a motor driver HAT, executes simple waypoint navigation (dead-reckoning + a compass/IMU heading correction), and reports telemetry back to the hub. Identical code on each rover with a different `ROVER_ID`.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (hub) | 1 |
| Raspberry Pi Zero 2 W (rover) | 2-4 |
| Two-wheel-drive robot chassis + motor driver HAT (per rover) | 1 each |
| MPU6050 IMU (heading correction, per rover) | 1 each |
| Ultrasonic sensor (basic obstacle avoidance, per rover) | 1 each |
| LiPo battery pack + voltage divider for battery reporting (per rover) | 1 each |

## Architecture

See [architecture.md](architecture.md). Data flow: the hub maintains a task queue of waypoints (relative x/y offsets, since this uses dead-reckoning rather than GPS/absolute positioning); each rover polls the hub's REST API for its next assigned waypoint, drives toward it using wheel-encoder-free timed dead-reckoning corrected by IMU heading, avoids obstacles reactively via the ultrasonic sensor, and reports position estimate/battery/status back over the same API; the hub's fleet monitor flags a rover unresponsive if it hasn't reported within `ROVER_TIMEOUT_SECONDS` and reassigns its current task to another available rover; a Flask dashboard renders a live top-down map of estimated rover positions and task status.

## Wiring / Connection Guide

Hub Pi: N/A — network/REST API + dashboard only.

| Rover Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 / GPIO27 (motor driver IN1/IN2, left) | 11 / 13 | Motor driver HAT left-wheel control |
| GPIO22 / GPIO23 (motor driver IN1/IN2, right) | 15 / 16 | Motor driver HAT right-wheel control |
| GPIO2 (SDA) / GPIO3 (SCL) | 3 / 5 | MPU6050 IMU |
| GPIO24 (trig) / GPIO25 (echo) | 18 / 22 | Ultrasonic sensor |
| ADC channel (via MCP3008 or resistor divider) | — | Battery voltage sense |

## Networking / Protocol

- Hub REST API on `http://<hub-ip>:5000`, token-authenticated (`.env`).
- `GET /api/rovers/<rover_id>/next-task` — rover polls for its next waypoint.
- `POST /api/rovers/<rover_id>/telemetry` — rover reports position/battery/status.
- Flask dashboard reads the same in-memory fleet state for the live map.

## Setup & Deployment (in order)

```bash
# 1. Hub Pi
pip3 install -r requirements.txt
cp src/pi-hub/.env.example src/pi-hub/.env   # set API_TOKEN
python3 src/pi-hub/swarm_coordinator.py   # task queue + fleet monitor + REST API + dashboard

# 2. Each rover Pi
sudo raspi-config nonint do_i2c 0
cp src/pi-rover-node/.env.example src/pi-rover-node/.env  # set HUB_HOST, API_TOKEN, ROVER_ID
python3 src/pi-rover-node/rover_node.py
```

## Known Limitations / Production-Readiness Gaps

- Position estimation is dead-reckoning (timed motor runs + IMU heading), which drifts over time — a real deployment would add wheel encoders or a positioning beacon system for drift correction.
- Task reassignment on rover timeout doesn't currently account for a rover that's merely out of Wi-Fi range but still physically fine (would resume the same task and potentially collide with the reassigned rover) — worth adding a "returned online" reconciliation step.
- No collision avoidance *between* rovers, only static-obstacle avoidance per rover.

## Extension Ideas

- Add a downward-facing camera + ArUco floor markers for absolute position correction instead of pure dead-reckoning.
- Add inter-rover awareness (each rover broadcasts its estimated position) for basic collision avoidance between rovers.
- Extend the task model beyond waypoints to simple pick-up/drop-off jobs for a warehouse-style demo.
