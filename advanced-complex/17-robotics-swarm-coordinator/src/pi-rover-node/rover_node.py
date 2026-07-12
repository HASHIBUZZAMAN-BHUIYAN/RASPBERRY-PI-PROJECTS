"""
Robotics Swarm Coordinator — rover node.

Deploy this identical script on each rover with a different .env
(ROVER_ID/credentials). Polls the hub for waypoint tasks, drives toward
them via timed dead-reckoning with IMU heading correction and reactive
ultrasonic obstacle avoidance, and reports telemetry back.
"""
import math
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

HUB_HOST = os.getenv("HUB_HOST", "localhost")
HUB_PORT = int(os.getenv("HUB_PORT", "5000"))
API_TOKEN = os.getenv("API_TOKEN", "dev-token-change-me")
ROVER_ID = os.getenv("ROVER_ID", "rover_1")

BASE_URL = f"http://{HUB_HOST}:{HUB_PORT}"
HEADERS = {"Authorization": f"Bearer {API_TOKEN}"}

MOTOR_LEFT_PINS = (17, 27)
MOTOR_RIGHT_PINS = (22, 23)
ULTRASONIC_TRIG_PIN = 24
ULTRASONIC_ECHO_PIN = 25

DRIVE_SPEED_MPS = 0.2
OBSTACLE_DISTANCE_CM = 20

try:
    import RPi.GPIO as GPIO
    import board
    import busio
    import adafruit_mpu6050
    HARDWARE_AVAILABLE = True
except (ImportError, RuntimeError, NotImplementedError):
    HARDWARE_AVAILABLE = False

position = {"x": 0.0, "y": 0.0, "heading_deg": 0.0}


def setup_hardware():
    if not HARDWARE_AVAILABLE:
        return None
    GPIO.setmode(GPIO.BCM)
    for pin in MOTOR_LEFT_PINS + MOTOR_RIGHT_PINS:
        GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)
    GPIO.setup(ULTRASONIC_TRIG_PIN, GPIO.OUT, initial=GPIO.LOW)
    GPIO.setup(ULTRASONIC_ECHO_PIN, GPIO.IN)

    i2c = busio.I2C(board.SCL, board.SDA)
    return adafruit_mpu6050.MPU6050(i2c)


def read_distance_cm() -> float:
    if not HARDWARE_AVAILABLE:
        return 999.0
    GPIO.output(ULTRASONIC_TRIG_PIN, GPIO.HIGH)
    time.sleep(0.00001)
    GPIO.output(ULTRASONIC_TRIG_PIN, GPIO.LOW)

    start = time.time()
    timeout = start + 0.04
    while GPIO.input(ULTRASONIC_ECHO_PIN) == 0 and time.time() < timeout:
        start = time.time()
    stop = time.time()
    while GPIO.input(ULTRASONIC_ECHO_PIN) == 1 and time.time() < timeout:
        stop = time.time()

    return (stop - start) * 34300 / 2


def drive(forward: bool, turn: float = 0.0, duration: float = 0.5):
    """turn: -1 (hard left) to +1 (hard right); 0 = straight."""
    if HARDWARE_AVAILABLE:
        left_on = forward and turn <= 0.5
        right_on = forward and turn >= -0.5
        GPIO.output(MOTOR_LEFT_PINS[0], GPIO.HIGH if left_on else GPIO.LOW)
        GPIO.output(MOTOR_RIGHT_PINS[0], GPIO.HIGH if right_on else GPIO.LOW)
    time.sleep(duration)
    stop_motors()


def stop_motors():
    if HARDWARE_AVAILABLE:
        for pin in MOTOR_LEFT_PINS + MOTOR_RIGHT_PINS:
            GPIO.output(pin, GPIO.LOW)


def get_heading_deg(mpu) -> float:
    if not HARDWARE_AVAILABLE or mpu is None:
        return position["heading_deg"]
    gyro_z = mpu.gyro[2]
    position["heading_deg"] = (position["heading_deg"] + gyro_z * 0.5) % 360
    return position["heading_deg"]


def navigate_to(mpu, target_x: float, target_y: float):
    dx, dy = target_x - position["x"], target_y - position["y"]
    distance = math.hypot(dx, dy)
    target_heading = math.degrees(math.atan2(dy, dx))

    while distance > 0.1:
        if read_distance_cm() < OBSTACLE_DISTANCE_CM:
            drive(forward=True, turn=1.0, duration=0.3)  # veer right around the obstacle
        else:
            current_heading = get_heading_deg(mpu)
            heading_error = (target_heading - current_heading + 180) % 360 - 180
            turn = max(-1.0, min(1.0, heading_error / 45.0))
            drive(forward=True, turn=turn, duration=0.5)

            step = DRIVE_SPEED_MPS * 0.5
            position["x"] += step * math.cos(math.radians(current_heading))
            position["y"] += step * math.sin(math.radians(current_heading))
            dx, dy = target_x - position["x"], target_y - position["y"]
            distance = math.hypot(dx, dy)

        report_telemetry("en_route")


def report_telemetry(status: str, battery_pct: float = 85.0):
    try:
        requests.post(
            f"{BASE_URL}/api/rovers/{ROVER_ID}/telemetry",
            json={"x": position["x"], "y": position["y"], "battery_pct": battery_pct, "status": status},
            headers=HEADERS, timeout=5,
        )
    except requests.RequestException as e:
        print(f"Telemetry post failed: {e}")


def fetch_next_task():
    try:
        resp = requests.get(f"{BASE_URL}/api/rovers/{ROVER_ID}/next-task", headers=HEADERS, timeout=10)
        if resp.status_code == 204:
            return None
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        print(f"Fetch task failed: {e}")
        return None


def main():
    mpu = setup_hardware()
    print(f"Rover '{ROVER_ID}' running, hub at {BASE_URL}. Ctrl+C to stop.")
    try:
        while True:
            task = fetch_next_task()
            if not task:
                time.sleep(3)
                continue

            print(f"[{ROVER_ID}] navigating to ({task['x']}, {task['y']})")
            navigate_to(mpu, task["x"], task["y"])
            report_telemetry("task_complete")
            print(f"[{ROVER_ID}] task {task['id']} complete")
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        stop_motors()
        if HARDWARE_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
