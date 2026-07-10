#!/usr/bin/env python3
"""
Smart Doorbell with Piezo Chime
----------------------------------
Plays a "ding-dong" two-tone chime on a passive piezo buzzer whenever
the doorbell button is pressed, and flashes an LED in sync.

Wiring (BCM numbering):
    GPIO2  -> Push button (internal pull-up, other leg to GND)
    GPIO18 -> Passive piezo buzzer (PWM tone output)
    GPIO17 -> LED anode
"""
import time
import RPi.GPIO as GPIO
from gpiozero import Button, LED

BUTTON_PIN = 2
BUZZER_PIN = 18
LED_PIN = 17

# Musical notes for the chime (Hz) -- E5 then C5 is a classic "ding-dong".
DING_HZ = 659
DONG_HZ = 523
NOTE_DURATION = 0.4

GPIO.setmode(GPIO.BCM)
GPIO.setup(BUZZER_PIN, GPIO.OUT)
buzzer_pwm = GPIO.PWM(BUZZER_PIN, DING_HZ)

button = Button(BUTTON_PIN, pull_up=True, bounce_time=0.3)
led = LED(LED_PIN)


def play_tone(frequency_hz, duration_s):
    buzzer_pwm.ChangeFrequency(frequency_hz)
    buzzer_pwm.start(50)  # 50% duty cycle = audible square wave
    led.on()
    time.sleep(duration_s)
    buzzer_pwm.stop()
    led.off()


def play_chime():
    print(f"[{time.strftime('%H:%M:%S')}] Ding-dong! Someone's at the door.")
    play_tone(DING_HZ, NOTE_DURATION)
    time.sleep(0.05)
    play_tone(DONG_HZ, NOTE_DURATION)


def main():
    print("Doorbell ready. Press the button to ring. Ctrl+C to exit.")
    button.when_pressed = play_chime
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        buzzer_pwm.stop()
        led.off()
        GPIO.cleanup()
        print("\nDoorbell stopped.")


if __name__ == "__main__":
    main()
