"""
Water Leak & Flow Monitoring System — optional remote-control REST API.

Reads leak.db for history/status and lets an authenticated caller request a
valve re-open. This process never runs the safety loop itself — it is a
convenience layer only; the physical button on leak_guard.py always works
even if this API/process is down.
"""
import sqlite3
from functools import wraps

from flask import Flask, jsonify, request

import config

app = Flask(__name__)

# Simple file-based signal: api_server writes a "reopen requested" marker,
# leak_guard.py's loop can be extended to poll it (see architecture.md).
REOPEN_SIGNAL_PATH = "src/reopen_requested.flag"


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


@app.route("/api/status")
def api_status():
    conn = get_conn()
    latest = conn.execute("SELECT * FROM readings ORDER BY ts DESC LIMIT 1").fetchone()
    events = conn.execute("SELECT * FROM events ORDER BY ts DESC LIMIT 10").fetchall()
    conn.close()
    return jsonify({
        "latest_reading": dict(latest) if latest else {},
        "recent_events": [dict(e) for e in events],
    })


@app.route("/api/reopen-valve", methods=["POST"])
@require_token
def api_reopen_valve():
    with open(REOPEN_SIGNAL_PATH, "w") as f:
        f.write("1")
    return jsonify({"status": "reopen_requested"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.API_PORT, threaded=True)
