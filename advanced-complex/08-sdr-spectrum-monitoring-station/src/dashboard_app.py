"""
SDR Spectrum Monitoring Station — Flask-SocketIO dashboard (separate process).

Polls the waterfall PNG and detections database produced by sdr_scanner.py
and re-emits both to connected browsers over a WebSocket.
"""
import base64
import sqlite3
import threading
import time

from flask import Flask, jsonify, render_template
from flask_socketio import SocketIO

import config

app = Flask(__name__, template_folder="../dashboard/templates")
socketio = SocketIO(app, async_mode="threading")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/detections")
def api_detections():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM detections ORDER BY ts DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


def push_loop():
    while True:
        try:
            with open(config.WATERFALL_PNG_PATH, "rb") as f:
                encoded = base64.b64encode(f.read()).decode("ascii")
            socketio.emit("waterfall_update", {"image": encoded})
        except FileNotFoundError:
            pass
        time.sleep(0.5)


if __name__ == "__main__":
    threading.Thread(target=push_loop, daemon=True).start()
    socketio.run(app, host="0.0.0.0", port=config.DASHBOARD_PORT)
