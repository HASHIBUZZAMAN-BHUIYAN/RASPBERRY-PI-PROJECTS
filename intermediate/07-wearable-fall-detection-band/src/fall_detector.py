#!/usr/bin/env python3
"""
Wearable Fall-Detection Band
---------------------------------
Watches an MPU6050 accelerometer for a sudden-impact-then-stillness
pattern consistent with a fall, and raises a cancellable local alarm.

Wiring (BCM numbering):
    GPIO2/3 -> MPU6050 SDA/SCL (I2C)
    GPIO18  -> Buzzer
    GPIO27  -> Red LED
    GPIO17  -> Cancel button (internal pull-up, other leg to GND)
"""
import csv
import math
import os
import time

import board
import busio
from adafruit_mpu6050 import MPU6050
from gpiozero import Buzzer, LED, Button

BUZZER_PIN = 18
LED_PIN = 27
BUTTON_PIN = 17

SAMPLE_INTERVAL = 0.05        # ~20Hz polling
IMPACT_THRESHOLD_G = 2.5      # acceleration magnitude spike considered an "impact"
STILLNESS_WINDOW_S = 3.0      # how long to check for stillness after impact
STILLNESS_THRESHOLD_G = 0.25  # max deviation from 1g to count as "still"
CANCEL_WINDOW_SECONDS = 15    # time the wearer has to cancel a false alarm

CSV_PATH = os.path.join(os.path.dirname(__file__), "fall_log.csv")

i2c = busio.I2C(board.SCL, board.SDA)
mpu = MPU6050(i2c)

buzzer = Buzzer(BUZZER_PIN)
led = LED(LED_PIN)
cancel_button = Button(BUTTON_PIN, pull_up=True, bounce_time=0.3)


def ensure_csv_header():
    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(["timestamp", "result"])


def accel_magnitude_g():
    ax, ay, az = mpu.acceleration  # m/s^2
    magnitude_ms2 = math.sqrt(ax ** 2 + ay ** 2 + az ** 2)
    return magnitude_ms2 / 9.81  # convert to g's, where resting = ~1.0


def check_stillness():
    """Sample for STILLNESS_WINDOW_S and return True if acceleration
    stayed close to 1g the whole time (consistent with lying still)."""
    end_time = time.time() + STILLNESS_WINDOW_S
    while time.time() < end_time:
        g = accel_magnitude_g()
        if abs(g - 1.0) > STILLNESS_THRESHOLD_G:
            return False  # still moving significantly -> probably not a fall
        time.sleep(SAMPLE_INTERVAL)
    return True


def raise_alarm():
    print("!! POSSIBLE FALL DETECTED !! Press the cancel button if you're OK.")
    cancelled = False
    end_time = time.time() + CANCEL_WINDOW_SECONDS
    while time.time() < end_time:
        led.toggle()
        buzzer.toggle()
        if cancel_button.is_pressed:
            cancelled = True
            break
        time.sleep(0.3)

    led.off()
    buzzer.off()

    result = "CANCELLED_BY_USER" if cancelled else "UNCONFIRMED_FALL_LOGGED"
    print(result)
    with open(CSV_PATH, "a", newline="") as f:
        csv.writer(f).writerow([time.strftime("%Y-%m-%d %H:%M:%S"), result])

    if not cancelled:
        # This is where a real system would trigger an SMS/push
        # notification to a caregiver -- left as a placeholder here.
        print("(placeholder) Would notify caregiver here.")


def main():
    ensure_csv_header()
    print("Fall detector armed. Press Ctrl+C to exit.")
    try:
        while True:
            g = accel_magnitude_g()
            if g >= IMPACT_THRESHOLD_G:
                print(f"Impact spike detected: {g:.2f}g -- checking for stillness...")
                if check_stillness():
                    raise_alarm()
            time.sleep(SAMPLE_INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        led.off()
        buzzer.off()
        print("\nFall detector stopped.")


if __name__ == "__main__":
    main()
