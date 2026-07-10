#!/usr/bin/env python3
"""
Home Automation Relay Dashboard
------------------------------------
Flask web app that toggles a 4-channel relay board and supports a
simple per-channel daily on/off schedule, checked by a background
thread.

Wiring (BCM numbering):
    GPIO17 -> Relay CH1 IN
    GPIO27 -> Relay CH2 IN
    GPIO22 -> Relay CH3 IN
    GPIO5  -> Relay CH4 IN
"""
import threading
import time
from datetime import datetime

from flask import Flask, jsonify, render_template, request
from gpiozero import OutputDevice

app = Flask(__name__)

CHANNELS = {
    1: {"pin": 17, "name": "Living Room Lamp"},
    2: {"pin": 27, "name": "Fan"},
    3: {"pin": 22, "name": "Porch Light"},
    4: {"pin": 5, "name": "Aux Outlet"},
}

# Most relay boards are "active low" (a LOW signal energizes the relay).
relays = {ch: OutputDevice(cfg["pin"], active_high=False, initial_value=False)
          for ch, cfg in CHANNELS.items()}

# schedule[channel] = {"on": "HH:MM" or None, "off": "HH:MM" or None}
schedule = {ch: {"on": None, "off": None} for ch in CHANNELS}
_last_fired = {ch: None for ch in CHANNELS}  # dedupe within the same minute


def schedule_worker():
    """Background thread: once a minute, apply any scheduled on/off times."""
    while True:
        now_hm = datetime.now().strftime("%H:%M")
        for ch, times in schedule.items():
            if now_hm == _last_fired[ch]:
                continue
            if times["on"] == now_hm:
                relays[ch].on()
                _last_fired[ch] = now_hm
                print(f"Scheduled ON: channel {ch}")
            elif times["off"] == now_hm:
                relays[ch].off()
                _last_fired[ch] = now_hm
                print(f"Scheduled OFF: channel {ch}")
        time.sleep(20)


@app.route("/")
def index():
    state = {ch: {"name": cfg["name"], "on": relays[ch].value == 1,
                   "schedule": schedule[ch]}
              for ch, cfg in CHANNELS.items()}
    return render_template("index.html", channels=state)


@app.route("/api/toggle/<int:channel>", methods=["POST"])
def toggle(channel):
    if channel not in relays:
        return jsonify({"error": "unknown channel"}), 404
    relays[channel].toggle()
    return jsonify({"channel": channel, "on": relays[channel].value == 1})


@app.route("/api/schedule/<int:channel>", methods=["POST"])
def set_schedule(channel):
    if channel not in schedule:
        return jsonify({"error": "unknown channel"}), 404
    body = request.get_json(force=True)
    schedule[channel]["on"] = body.get("on") or None
    schedule[channel]["off"] = body.get("off") or None
    return jsonify({"channel": channel, "schedule": schedule[channel]})


if __name__ == "__main__":
    threading.Thread(target=schedule_worker, daemon=True).start()
    try:
        app.run(host="0.0.0.0", port=5000)
    finally:
        for relay in relays.values():
            relay.off()
