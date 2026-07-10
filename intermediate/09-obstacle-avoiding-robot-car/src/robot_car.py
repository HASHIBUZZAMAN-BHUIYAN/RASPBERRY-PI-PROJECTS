#!/usr/bin/env python3
"""
Obstacle-Avoiding Robot Car
--------------------------------
Drives forward and reactively turns away from obstacles detected by a
front-facing HC-SR04 ultrasonic sensor.

Wiring (BCM numbering):
    GPIO23/24/12 -> L298N IN1/IN2/ENA (left motor)
    GPIO27/22/13 -> L298N IN3/IN4/ENB (right motor)
    GPIO5        -> HC-SR04 TRIG
    GPIO6        -> HC-SR04 ECHO (via voltage divider)
"""
import random
import time

from gpiozero import Robot, DistanceSensor, Motor

STOP_DISTANCE_M = 0.25    # start avoidance when an obstacle is this close
CRUISE_SPEED = 0.6        # 0.0-1.0
TURN_SPEED = 0.6
REVERSE_SECONDS = 0.4
TURN_SECONDS = 0.6

robot = Robot(
    left=Motor(forward=23, backward=24, enable=12),
    right=Motor(forward=27, backward=22, enable=13),
)
sonar = DistanceSensor(echo=6, trigger=5, max_distance=2.0)


def avoid_obstacle():
    """Reverse briefly, then turn a random direction to avoid getting
    stuck oscillating against the same wall/corner repeatedly."""
    print("Obstacle detected! Reversing and turning...")
    robot.backward(speed=CRUISE_SPEED)
    time.sleep(REVERSE_SECONDS)

    if random.choice([True, False]):
        robot.left(speed=TURN_SPEED)
    else:
        robot.right(speed=TURN_SPEED)
    time.sleep(TURN_SECONDS)

    robot.stop()


def main():
    print("Robot car starting. Press Ctrl+C to stop.")
    try:
        while True:
            distance_m = sonar.distance
            if distance_m < STOP_DISTANCE_M:
                robot.stop()
                avoid_obstacle()
            else:
                robot.forward(speed=CRUISE_SPEED)
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        robot.stop()
        print("\nRobot stopped.")


if __name__ == "__main__":
    main()
