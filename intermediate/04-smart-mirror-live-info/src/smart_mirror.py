#!/usr/bin/env python3
"""
Smart Mirror with Live Info
--------------------------------
Full-screen Tkinter clock/weather display that blanks the monitor
when a PIR sensor reports no one is in front of the mirror, and wakes
it on motion.

Wiring (BCM numbering):
    GPIO4 -> PIR sensor OUT
"""
import subprocess
import threading
import time
import tkinter as tk

import requests
from gpiozero import MotionSensor

# --- Placeholders: fill in with your own values ---
WEATHER_API_KEY = "YOUR_OPENWEATHERMAP_API_KEY"  # https://openweathermap.org/api
WEATHER_CITY = "London,UK"
WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"

PIR_PIN = 4
WEATHER_REFRESH_SECONDS = 600  # 10 minutes -- weather doesn't need to be sub-minute fresh

pir = MotionSensor(PIR_PIN)
weather_text = "Loading weather..."


def fetch_weather_loop():
    """Runs forever on a background thread, refreshing the weather text."""
    global weather_text
    while True:
        try:
            resp = requests.get(
                WEATHER_URL,
                params={"q": WEATHER_CITY, "appid": WEATHER_API_KEY,
                        "units": "metric"},
                timeout=10,
            )
            data = resp.json()
            temp = data["main"]["temp"]
            condition = data["weather"][0]["description"].title()
            weather_text = f"{temp:.0f}C - {condition}"
        except Exception as err:  # noqa: BLE001 - never let a bad API call kill the mirror
            weather_text = "Weather unavailable"
            print(f"Weather fetch failed: {err}")
        time.sleep(WEATHER_REFRESH_SECONDS)


def screen_power(on: bool):
    """Blank/wake the physical display via X11 DPMS. On a Wayland
    session (default on newer Pi OS), swap this for `wlopm` or your
    compositor's equivalent screen-power command."""
    state = "on" if on else "off"
    try:
        subprocess.run(["xset", "dpms", "force", state], check=False)
    except FileNotFoundError:
        print("xset not found -- skipping screen power control.")


class MirrorUI:
    def __init__(self, root):
        self.root = root
        root.configure(bg="black")
        root.attributes("-fullscreen", True)

        self.clock_label = tk.Label(root, font=("Helvetica", 96), fg="white", bg="black")
        self.clock_label.pack(expand=True)

        self.date_label = tk.Label(root, font=("Helvetica", 28), fg="white", bg="black")
        self.date_label.pack()

        self.weather_label = tk.Label(root, font=("Helvetica", 28), fg="white", bg="black")
        self.weather_label.pack(pady=20)

        root.bind("<Escape>", lambda e: root.destroy())  # convenient exit while developing
        self.tick()

    def tick(self):
        now = time.localtime()
        self.clock_label.config(text=time.strftime("%H:%M:%S", now))
        self.date_label.config(text=time.strftime("%A, %B %d %Y", now))
        self.weather_label.config(text=weather_text)
        self.root.after(1000, self.tick)


def pir_watcher():
    """Keeps the display awake only while presence is detected."""
    pir.when_motion = lambda: screen_power(True)
    pir.when_no_motion = lambda: screen_power(False)


def main():
    threading.Thread(target=fetch_weather_loop, daemon=True).start()
    pir_watcher()

    root = tk.Tk()
    MirrorUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
