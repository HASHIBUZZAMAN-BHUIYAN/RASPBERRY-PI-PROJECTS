# Obstacle-Avoiding Robot Car

A two-wheel-drive robot chassis that drives forward autonomously and steers around obstacles it detects with a front-facing ultrasonic sensor.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 4B+ — motor control + a single ultrasonic sensor is a light real-time loop; the 4B+ handles it comfortably and keeps build cost down for a bump-and-scrape robot.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply/battery pack) | 1 |
| L298N dual H-bridge motor driver module | 1 |
| DC gear motors + wheels | 2 |
| Caster wheel (for a 2WD+caster chassis) | 1 |
| HC-SR04 ultrasonic distance sensor | 1 |
| 1 kΩ resistor | 1 |
| 2 kΩ resistor | 1 |
| Robot chassis kit | 1 |
| Battery pack (separate from Pi power, for the motors) | 1 |
| Jumper wires | ~14 |

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO23 | 16 | L298N IN1 (left motor direction A) |
| GPIO24 | 18 | L298N IN2 (left motor direction B) |
| GPIO12 | 32 | L298N ENA (left motor speed, PWM) |
| GPIO27 | 13 | L298N IN3 (right motor direction A) |
| GPIO22 | 15 | L298N IN4 (right motor direction B) |
| GPIO13 | 33 | L298N ENB (right motor speed, PWM) |
| GND | 6 | L298N GND (common ground with Pi) |
| GPIO5 | 29 | HC-SR04 TRIG |
| GPIO6 | 31 | HC-SR04 ECHO **(via voltage divider)** |
| 5V | 2 | HC-SR04 VCC |

The L298N's motor power input (12V or per your motor's rating) comes
from the separate battery pack, **not** from the Pi — only logic-level
control pins (IN1-4, ENA/ENB) and a shared GND connect to the Pi.

## How It Works

`gpiozero.Robot` wraps the two motor-driver channels into simple `forward()`/`left()`/`right()`/`stop()` calls, using PWM on the enable pins for speed control. The main loop drives forward while continuously polling the HC-SR04; when an obstacle is detected within `STOP_DISTANCE_M`, the robot stops, reverses briefly, turns in a semi-random direction (alternating left/right to avoid getting stuck oscillating against the same wall), and resumes forward driving — a classic reactive "bump and turn" obstacle-avoidance behavior.

## Setup & Run

```bash
sudo apt update
sudo apt install -y python3-pip
pip3 install -r requirements.txt

python3 src/robot_car.py
```

Place the robot on the floor with room to maneuver before starting —
it begins driving forward immediately. Press `Ctrl+C` to stop (motors
are cut immediately).

## Possible Extensions

- Add a second ultrasonic sensor on a servo-panned mount to "look" left/right before choosing a turn direction, instead of alternating blindly.
- Add wheel encoders for basic odometry (distance-traveled tracking).
- Swap the reactive logic for a simple SLAM/mapping approach using a LiDAR module for smarter navigation.
