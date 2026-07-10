#!/usr/bin/env python3
"""
Soil Moisture Plant Watering Alert
--------------------------------------
Polls a soil moisture sensor's digital (DO) output and raises an
LED + buzzer alert when the soil has dried below the module's
onboard-calibrated threshold.

Wiring (BCM numbering):
    GPIO17 -> Soil sensor DO (digital output, active LOW = dry on most modules)
    GPIO27 -> LED anode
    GPIO22 -> Buzzer +
"""
import time
from gpiozero import DigitalInputDevice, LED, Buzzer

SENSOR_PIN = 17
LED_PIN = 27
BUZZER_PIN = 22

# Most cheap soil sensor modules pull DO LOW when soil is dry (below the
# threshold set by the onboard potentiometer) and HIGH when moist.
# pull_up here just sets the idle state; the sensor module drives the pin.
DRY_IS_LOW = True

CHECK_INTERVAL = 300  # seconds (5 min) -- soil moisture changes slowly

sensor = DigitalInputDevice(SENSOR_PIN)
led = LED(LED_PIN)
buzzer = Buzzer(BUZZER_PIN)


def is_dry():
    reading_high = sensor.value == 1
    return (not reading_high) if DRY_IS_LOW else reading_high


def chirp():
    for _ in range(2):
        buzzer.on()
        time.sleep(0.1)
        buzzer.off()
        time.sleep(0.1)


def main():
    print("Soil moisture watchdog running. Press Ctrl+C to exit.")
    try:
        while True:
            if is_dry():
                print(f"[{time.strftime('%H:%M:%S')}] Soil is DRY - water me!")
                led.on()
                chirp()
            else:
                print(f"[{time.strftime('%H:%M:%S')}] Soil moisture OK.")
                led.off()
            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        led.off()
        buzzer.off()
        print("\nWatchdog stopped.")


if __name__ == "__main__":
    main()
