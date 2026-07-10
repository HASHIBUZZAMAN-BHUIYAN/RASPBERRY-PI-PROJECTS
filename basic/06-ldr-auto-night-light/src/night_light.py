#!/usr/bin/env python3
"""
LDR Automatic Night Light
----------------------------
Reads ambient light level from an LDR using the RC charge-timing trick
(no ADC chip needed) and switches a relay-controlled lamp on at dusk.

Wiring (BCM numbering):
    GPIO18 -> RC sensing node (LDR + capacitor junction)
    GPIO23 -> Relay module IN
"""
import time
import RPi.GPIO as GPIO

SENSE_PIN = 18
RELAY_PIN = 23

# Charge-time threshold (in loop iterations) above which we consider it
# "dark". Higher LDR resistance (darkness) = slower capacitor charge =
# higher count. Calibrate this for your specific LDR/capacitor pair by
# watching the printed values while covering/uncovering the sensor.
DARK_THRESHOLD = 8000
HYSTERESIS = 500  # avoids relay chatter right at the threshold boundary

POLL_INTERVAL = 5  # seconds between light-level checks

GPIO.setmode(GPIO.BCM)
GPIO.setup(RELAY_PIN, GPIO.OUT)
GPIO.output(RELAY_PIN, GPIO.LOW)

lamp_on = False


def read_charge_time():
    """Discharge the capacitor, then count how long it takes to charge
    back up through the LDR. Returns a relative 'darkness' count."""
    # Discharge fully.
    GPIO.setup(SENSE_PIN, GPIO.OUT)
    GPIO.output(SENSE_PIN, GPIO.LOW)
    time.sleep(0.1)

    # Switch to input and count until the capacitor charges past the
    # digital HIGH threshold.
    GPIO.setup(SENSE_PIN, GPIO.IN)
    count = 0
    while GPIO.input(SENSE_PIN) == GPIO.LOW:
        count += 1
        if count > 200000:  # safety cap in case of a wiring fault
            break
    return count


def set_lamp(on: bool):
    global lamp_on
    if on != lamp_on:
        GPIO.output(RELAY_PIN, GPIO.HIGH if on else GPIO.LOW)
        lamp_on = on
        print(f"Lamp turned {'ON' if on else 'OFF'}")


def main():
    print("Night light running. Press Ctrl+C to exit.")
    try:
        while True:
            reading = read_charge_time()
            print(f"Charge-time reading: {reading}")

            if reading > DARK_THRESHOLD + HYSTERESIS:
                set_lamp(True)
            elif reading < DARK_THRESHOLD - HYSTERESIS:
                set_lamp(False)
            # Inside the hysteresis band: leave the lamp state unchanged.

            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        GPIO.output(RELAY_PIN, GPIO.LOW)
        GPIO.cleanup()
        print("\nNight light stopped, relay off.")


if __name__ == "__main__":
    main()
