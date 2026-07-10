#!/usr/bin/env python3
"""
LED Traffic Light Sequencer
----------------------------
Cycles a red/yellow/green LED trio through a standard traffic-light
pattern. A pedestrian push button can request an early change to red.

Wiring (BCM numbering):
    GPIO17 -> Red LED
    GPIO27 -> Yellow LED
    GPIO22 -> Green LED
    GPIO23 -> Pedestrian button (internal pull-up, button to GND)
"""
import time
import threading
from gpiozero import LED, Button

# --- Pin configuration ---
RED = LED(17)
YELLOW = LED(27)
GREEN = LED(22)
PED_BUTTON = Button(23, pull_up=True, bounce_time=0.05)

# --- Timing (seconds) ---
GREEN_TIME = 8
YELLOW_TIME = 2
RED_TIME = 6

# Shared flag set by the button-watcher thread; read by the main loop
# so a pedestrian request can cut the current green phase short.
pedestrian_requested = threading.Event()


def watch_button():
    """Runs in a background thread, waiting for button presses forever."""
    while True:
        PED_BUTTON.wait_for_press()
        pedestrian_requested.set()
        print("Pedestrian crossing requested.")
        # Debounce: ignore further presses until the request is served.
        time.sleep(1)


def wait_or_skip(seconds):
    """Sleep in small increments so a pedestrian request can cut it short."""
    elapsed = 0.0
    step = 0.1
    while elapsed < seconds:
        if pedestrian_requested.is_set():
            print("Cutting green phase short for pedestrian.")
            return
        time.sleep(step)
        elapsed += step


def main():
    threading.Thread(target=watch_button, daemon=True).start()
    print("Traffic light running. Press Ctrl+C to exit.")

    try:
        while True:
            # Green phase (interruptible by pedestrian button)
            RED.off()
            YELLOW.off()
            GREEN.on()
            wait_or_skip(GREEN_TIME)
            pedestrian_requested.clear()

            # Yellow phase (warning before red)
            GREEN.off()
            YELLOW.on()
            time.sleep(YELLOW_TIME)

            # Red phase (safe to cross)
            YELLOW.off()
            RED.on()
            time.sleep(RED_TIME)
    finally:
        # Always leave the LEDs in a known-off state on exit.
        RED.off()
        YELLOW.off()
        GREEN.off()
        print("\nAll LEDs off. Goodbye.")


if __name__ == "__main__":
    main()
