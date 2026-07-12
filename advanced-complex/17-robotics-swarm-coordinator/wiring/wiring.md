# Wiring — Robotics Swarm Coordinator

## Hub Pi

N/A — REST API + dashboard only, no GPIO wiring.

## Each Rover Pi

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | Motor driver left IN1 |
| GPIO27 | 13 | Motor driver left IN2 |
| GPIO22 | 15 | Motor driver right IN1 |
| GPIO23 | 16 | Motor driver right IN2 |
| GPIO2 (SDA) / GPIO3 (SCL) | 3 / 5 | MPU6050 IMU |
| GPIO24 | 18 | Ultrasonic sensor TRIG |
| GPIO25 | 22 | Ultrasonic sensor ECHO (via voltage divider to 3.3V logic) |
| MCP3008 CH0 (optional) | — | Battery voltage sense (via divider) |

Motor driver HAT power comes from the rover's own drive battery, not the Pi's 5V rail.
