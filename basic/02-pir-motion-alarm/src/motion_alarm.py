#!/usr/bin/env python3
"""
PIR Motion-Activated Alarm
---------------------------
Watches a PIR sensor and sounds a buzzer + lights an LED when motion
is detected.

Wiring (BCM numbering):
    GPIO4  -> PIR sensor OUT
    GPIO18 -> Piezo buzzer (+)
    GPIO27 -> LED anode
"""
import time
from gpiozero import MotionSensor, Buzzer, LED

PIR_PIN = 4
BUZZER_PIN = 18
LED_PIN = 27

# PIR sensors need a warm-up period after power-on for the onboard
# calibration to settle; readings before this are unreliable.
WARMUP_SECONDS = 30

pir = MotionSensor(PIR_PIN)
buzzer = Buzzer(BUZZER_PIN)
led = LED(LED_PIN)


def beep_pattern(times=3, on_time=0.15, off_time=0.15):
    """A short attention-getting beep burst rather than one long tone."""
    for _ in range(times):
        buzzer.on()
        time.sleep(on_time)
        buzzer.off()
        time.sleep(off_time)


def on_motion():
    print(f"[{time.strftime('%H:%M:%S')}] Motion detected!")
    led.on()
    beep_pattern()


def on_no_motion():
    print(f"[{time.strftime('%H:%M:%S')}] Area clear.")
    led.off()


def main():
    print(f"Warming up PIR sensor for {WARMUP_SECONDS}s, please wait...")
    time.sleep(WARMUP_SECONDS)
    print("Sensor ready. Watching for motion (Ctrl+C to exit)...")

    pir.when_motion = on_motion
    pir.when_no_motion = on_no_motion

    try:
        # gpiozero callbacks run on their own thread; keep the main
        # thread alive so the program doesn't exit immediately.
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        led.off()
        buzzer.off()
        print("\nAlarm stopped.")


if __name__ == "__main__":
    main()
