#!/usr/bin/env python3
"""
Servo-Controlled Pet Feeder Timer
-------------------------------------
Sweeps a servo-driven gate open/closed at scheduled times each day to
dispense pet food, with a manual "feed now" button.

Wiring (BCM numbering):
    GPIO18 -> Servo signal
    GPIO17 -> Manual feed button (internal pull-up, other leg to GND)
"""
import time
from datetime import datetime
from gpiozero import AngularServo, Button

SERVO_PIN = 18
BUTTON_PIN = 17

# Times of day (24h "HH:MM") the feeder should automatically dispense.
FEED_TIMES = ["07:30", "18:00"]

CLOSED_ANGLE = 0
OPEN_ANGLE = 90
DISPENSE_HOLD_SECONDS = 1.5

# SG90 servos expect a 0.5-2.5ms pulse width range; setting these
# explicitly gives more accurate angle control than the gpiozero defaults.
servo = AngularServo(
    SERVO_PIN, min_angle=0, max_angle=180,
    min_pulse_width=0.0005, max_pulse_width=0.0025,
)
button = Button(BUTTON_PIN, pull_up=True, bounce_time=0.3)

# Tracks the last minute we auto-fed, so a match doesn't refire for the
# full 60 seconds it remains "true".
last_fed_minute = None


def dispense():
    print(f"[{time.strftime('%H:%M:%S')}] Dispensing food...")
    servo.angle = OPEN_ANGLE
    time.sleep(DISPENSE_HOLD_SECONDS)
    servo.angle = CLOSED_ANGLE
    time.sleep(0.5)
    servo.detach()  # stop sending pulses between feeds to reduce servo jitter/heat


def check_schedule():
    global last_fed_minute
    now_hm = datetime.now().strftime("%H:%M")
    if now_hm in FEED_TIMES and now_hm != last_fed_minute:
        dispense()
        last_fed_minute = now_hm


def main():
    print("Pet feeder armed. Scheduled times:", ", ".join(FEED_TIMES))
    print("Press the button anytime for a manual feed. Ctrl+C to exit.")
    servo.angle = CLOSED_ANGLE
    servo.detach()

    button.when_pressed = dispense

    try:
        while True:
            check_schedule()
            time.sleep(20)  # check schedule a few times a minute
    except KeyboardInterrupt:
        pass
    finally:
        servo.angle = CLOSED_ANGLE
        time.sleep(0.5)
        servo.detach()
        print("\nFeeder stopped, gate closed.")


if __name__ == "__main__":
    main()
