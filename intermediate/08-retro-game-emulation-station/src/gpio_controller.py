#!/usr/bin/env python3
"""
Retro Game Emulation Station - GPIO Controller Daemon
-----------------------------------------------------------
Maps 8 physical arcade buttons to keyboard key events via a virtual
uinput keyboard device, so RetroArch/EmulationStation see standard
keypresses with no USB encoder hardware required.

Wiring (BCM numbering, all buttons: leg A -> GPIO, leg B -> shared GND):
    GPIO5  -> Up       GPIO6  -> Down
    GPIO13 -> Left     GPIO19 -> Right
    GPIO26 -> A        GPIO16 -> B
    GPIO20 -> Start    GPIO21 -> Select

Must be run as root (uinput device creation requires it):
    sudo python3 gpio_controller.py
"""
import time

import uinput
from gpiozero import Button

# EmulationStation's default keyboard bindings.
BUTTON_MAP = {
    5: uinput.KEY_UP,
    6: uinput.KEY_DOWN,
    13: uinput.KEY_LEFT,
    19: uinput.KEY_RIGHT,
    26: uinput.KEY_Z,       # "A" / confirm
    16: uinput.KEY_X,       # "B" / back
    20: uinput.KEY_ENTER,   # Start
    21: uinput.KEY_RIGHTSHIFT,  # Select
}

DEBOUNCE_SECONDS = 0.05


def main():
    # Register every key we might emit up front, as uinput requires.
    device = uinput.Device(list(BUTTON_MAP.values()))

    buttons = {}
    for pin, key in BUTTON_MAP.items():
        btn = Button(pin, pull_up=True, bounce_time=DEBOUNCE_SECONDS)
        # Default-arg trick to correctly capture `key` per-iteration in the lambda.
        btn.when_pressed = lambda key=key: device.emit(key, 1)
        btn.when_released = lambda key=key: device.emit(key, 0)
        buttons[pin] = btn

    print(f"GPIO controller daemon running with {len(buttons)} buttons mapped.")
    print("Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nController daemon stopped.")


if __name__ == "__main__":
    main()
