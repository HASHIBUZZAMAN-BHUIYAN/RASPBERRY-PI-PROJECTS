#!/usr/bin/env python3
"""
RFID Door Access Control
-----------------------------
Scans RFID cards on an MFRC522 reader, checks the UID against an
authorized list, actuates a servo door latch on success, and logs
every attempt to CSV.

Wiring (BCM numbering, SPI0):
    GPIO10 -> RC522 MOSI      GPIO9  -> RC522 MISO
    GPIO11 -> RC522 SCK       GPIO8  -> RC522 SDA (SS/CE0)
    GPIO25 -> RC522 RST       GPIO18 -> Servo signal (latch)
    GPIO17 -> Green LED       GPIO27 -> Red LED
"""
import csv
import os
import time

from mfrc522 import SimpleMFRC522
from gpiozero import AngularServo, LED

# Map known card UIDs (as read by SimpleMFRC522) to holder names.
# Scan an unknown card first -- its UID is printed to the console --
# then add it here.
AUTHORIZED_CARDS = {
    123456789012: "Alice",
    # 987654321098: "Bob",
}

SERVO_PIN = 18
GREEN_LED_PIN = 17
RED_LED_PIN = 27

LOCKED_ANGLE = 0
UNLOCKED_ANGLE = 90
UNLOCK_HOLD_SECONDS = 4

CSV_PATH = os.path.join(os.path.dirname(__file__), "access_log.csv")

reader = SimpleMFRC522()
latch = AngularServo(SERVO_PIN, min_angle=0, max_angle=180,
                      min_pulse_width=0.0005, max_pulse_width=0.0025)
green_led = LED(GREEN_LED_PIN)
red_led = LED(RED_LED_PIN)


def ensure_csv_header():
    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(["timestamp", "uid", "name", "result"])


def log_attempt(uid, name, result):
    with open(CSV_PATH, "a", newline="") as f:
        csv.writer(f).writerow([time.strftime("%Y-%m-%d %H:%M:%S"), uid, name, result])


def unlock_door():
    latch.angle = UNLOCKED_ANGLE
    time.sleep(UNLOCK_HOLD_SECONDS)
    latch.angle = LOCKED_ANGLE
    time.sleep(0.5)
    latch.detach()


def grant_access(uid, name):
    print(f"ACCESS GRANTED: {name} ({uid})")
    green_led.on()
    unlock_door()
    green_led.off()
    log_attempt(uid, name, "GRANTED")


def deny_access(uid):
    print(f"ACCESS DENIED: unrecognized card ({uid})")
    for _ in range(3):
        red_led.on()
        time.sleep(0.2)
        red_led.off()
        time.sleep(0.2)
    log_attempt(uid, "UNKNOWN", "DENIED")


def main():
    ensure_csv_header()
    latch.angle = LOCKED_ANGLE
    latch.detach()
    print("RFID lock armed. Scan a card (Ctrl+C to exit)...")

    try:
        while True:
            uid, _text = reader.read()  # blocks until a card is scanned
            if uid in AUTHORIZED_CARDS:
                grant_access(uid, AUTHORIZED_CARDS[uid])
            else:
                deny_access(uid)
            time.sleep(1)  # brief pause to avoid double-reads of the same tap
    except KeyboardInterrupt:
        pass
    finally:
        green_led.off()
        red_led.off()
        print("\nRFID lock stopped.")


if __name__ == "__main__":
    main()
