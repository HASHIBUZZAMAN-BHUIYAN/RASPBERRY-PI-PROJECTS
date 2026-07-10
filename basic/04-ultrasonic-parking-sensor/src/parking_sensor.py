#!/usr/bin/env python3
"""
Ultrasonic Parking Sensor
---------------------------
Measures distance with an HC-SR04 and drives a green/yellow/red LED
"traffic light" plus a buzzer that beeps faster as an object gets closer.

Wiring (BCM numbering):
    GPIO23 -> HC-SR04 TRIG
    GPIO24 -> HC-SR04 ECHO (through a 5V->3.3V voltage divider!)
    GPIO17 -> Green LED
    GPIO27 -> Yellow LED
    GPIO22 -> Red LED
    GPIO18 -> Buzzer
"""
import time
from gpiozero import DistanceSensor, LED, Buzzer

TRIG_PIN = 23
ECHO_PIN = 24

# Distance thresholds (meters) for each zone.
SAFE_DISTANCE = 1.0     # > 1.0m: all clear, green only
CAUTION_DISTANCE = 0.5  # 0.5-1.0m: caution, yellow
STOP_DISTANCE = 0.2     # < 0.2m: stop zone, red + fast beeping

sensor = DistanceSensor(echo=ECHO_PIN, trigger=TRIG_PIN, max_distance=2.0)
green = LED(17)
yellow = LED(27)
red = LED(22)
buzzer = Buzzer(18)


def set_zone(distance_m):
    """Light the correct LED for the current distance band."""
    green.off()
    yellow.off()
    red.off()
    if distance_m > SAFE_DISTANCE:
        green.on()
    elif distance_m > CAUTION_DISTANCE:
        yellow.on()
    else:
        red.on()


def beep_for_distance(distance_m):
    """Beep the buzzer with a rate proportional to closeness once inside
    the stop zone -- the closer the object, the faster the beeping,
    just like a real reversing sensor."""
    if distance_m >= STOP_DISTANCE:
        buzzer.off()
        return
    # Map distance (0..STOP_DISTANCE) to a beep interval (0.05..0.3s).
    interval = max(0.05, (distance_m / STOP_DISTANCE) * 0.3)
    buzzer.on()
    time.sleep(interval / 2)
    buzzer.off()
    time.sleep(interval / 2)


def main():
    print("Parking sensor active. Press Ctrl+C to exit.")
    try:
        while True:
            distance_m = sensor.distance  # gpiozero returns meters
            print(f"Distance: {distance_m * 100:.1f} cm")
            set_zone(distance_m)
            beep_for_distance(distance_m)
            if distance_m >= STOP_DISTANCE:
                time.sleep(0.2)  # slower polling when not in stop zone
    except KeyboardInterrupt:
        pass
    finally:
        green.off()
        yellow.off()
        red.off()
        buzzer.off()
        print("\nSensor stopped, outputs cleared.")


if __name__ == "__main__":
    main()
