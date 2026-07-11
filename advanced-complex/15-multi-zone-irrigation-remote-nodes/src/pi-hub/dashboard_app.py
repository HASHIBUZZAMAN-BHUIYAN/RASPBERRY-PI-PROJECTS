"""Flask dashboard — per-zone moisture history and watering log."""
import sqlite3

from flask import Flask, jsonify, request, render_template

import config

app = Flask(__name__, template_folder="../../dashboard/templates")


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/moisture")
def api_moisture():
    zone = request.args.get("zone")
    hours = float(request.args.get("hours", 48))
    conn = get_conn()
    if zone:
        rows = conn.execute(
            "SELECT ts, moisture_pct FROM moisture_readings WHERE zone=? AND ts >= datetime('now', ?) ORDER BY ts",
            (zone, f"-{hours} hours"),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT ts, zone, moisture_pct FROM moisture_readings ORDER BY ts DESC LIMIT 50"
        ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/log")
def api_log():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM watering_log ORDER BY ts DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
