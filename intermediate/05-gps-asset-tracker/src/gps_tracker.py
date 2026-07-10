#!/usr/bin/env python3
"""
GPS Asset/Vehicle Tracker with Live Map
--------------------------------------------
Reads NMEA sentences from a NEO-6M GPS module over UART, logs
breadcrumbs to CSV, and serves a live Leaflet.js map over Flask.

Wiring (BCM numbering, hardware UART):
    GPIO14 (TXD) -> GPS RX
    GPIO15 (RXD) -> GPS TX
"""
import csv
import os
import threading
import time

import pynmea2
import serial
from flask import Flask, jsonify, render_template

SERIAL_PORT = "/dev/serial0"
BAUD_RATE = 9600

CSV_PATH = os.path.join(os.path.dirname(__file__), "track_log.csv")
MAX_TRAIL_POINTS = 200  # how many recent points the map keeps in memory

app = Flask(__name__)

latest_position = {"lat": None, "lon": None, "altitude_m": None,
                    "satellites": None, "timestamp": None}
trail = []  # list of {lat, lon} dicts, most recent last


def ensure_csv_header():
    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(["timestamp", "lat", "lon", "altitude_m", "satellites"])


def gps_reader_loop():
    """Runs forever on a background thread, parsing NMEA sentences."""
    ensure_csv_header()
    with serial.Serial(SERIAL_PORT, baudrate=BAUD_RATE, timeout=1) as ser:
        while True:
            try:
                raw_line = ser.readline().decode("ascii", errors="replace").strip()
            except serial.SerialException as err:
                print(f"Serial read error: {err}")
                time.sleep(1)
                continue

            if not raw_line.startswith("$GPGGA") and not raw_line.startswith("$GNGGA"):
                continue  # GGA sentences carry the fix we care about

            try:
                msg = pynmea2.parse(raw_line)
            except pynmea2.ParseError:
                continue

            if msg.gps_qual == 0 or msg.latitude == 0:
                continue  # no fix yet

            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            latest_position.update({
                "lat": msg.latitude,
                "lon": msg.longitude,
                "altitude_m": msg.altitude,
                "satellites": msg.num_sats,
                "timestamp": timestamp,
            })
            trail.append({"lat": msg.latitude, "lon": msg.longitude})
            if len(trail) > MAX_TRAIL_POINTS:
                trail.pop(0)

            with open(CSV_PATH, "a", newline="") as f:
                csv.writer(f).writerow(
                    [timestamp, msg.latitude, msg.longitude, msg.altitude, msg.num_sats]
                )
            print(f"{timestamp}  {msg.latitude:.6f}, {msg.longitude:.6f}  "
                  f"sats={msg.num_sats}")


@app.route("/")
def index():
    return render_template("map.html")


@app.route("/api/position")
def api_position():
    return jsonify({"current": latest_position, "trail": trail})


if __name__ == "__main__":
    threading.Thread(target=gps_reader_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=5000)
