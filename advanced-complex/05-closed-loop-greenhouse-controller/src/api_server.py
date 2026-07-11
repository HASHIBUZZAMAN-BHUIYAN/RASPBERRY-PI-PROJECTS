"""
Closed-Loop Greenhouse Climate Controller — REST API (separate process).

Reads greenhouse.db (WAL mode) for state/history and inserts pending
setpoint overrides for control_loop.py to pick up. Never touches GPIO.
"""
import sqlite3
from datetime import datetime
from functools import wraps

from flask import Flask, jsonify, request

import config

app = Flask(__name__)


def require_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if auth != f"Bearer {config.API_TOKEN}":
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/api/state")
def api_state():
    conn = get_conn()
    row = conn.execute("SELECT * FROM log ORDER BY ts DESC LIMIT 1").fetchone()
    conn.close()
    return jsonify(dict(row) if row else {})


@app.route("/api/history")
def api_history():
    metric = request.args.get("metric", "temperature_c")
    hours = float(request.args.get("hours", 24))
    conn = get_conn()
    rows = conn.execute(
        f"SELECT ts, {metric} as value FROM log WHERE ts >= datetime('now', ?) ORDER BY ts",
        (f"-{hours} hours",),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/setpoint", methods=["POST"])
@require_token
def api_setpoint():
    data = request.get_json(force=True)
    metric = data.get("metric")
    value = data.get("value")
    if metric not in config.DEFAULT_SETPOINTS or not isinstance(value, (int, float)):
        return jsonify({"error": "invalid metric or value"}), 400

    conn = get_conn()
    conn.execute(
        "INSERT INTO setpoints (ts, metric, value) VALUES (?, ?, ?)",
        (datetime.now().isoformat(), metric, value),
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "queued", "metric": metric, "value": value})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.API_PORT, threaded=True)
