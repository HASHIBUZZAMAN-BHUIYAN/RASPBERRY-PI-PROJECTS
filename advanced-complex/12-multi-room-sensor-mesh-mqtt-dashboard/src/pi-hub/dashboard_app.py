"""Flask dashboard — per-room live readings, history, and node health."""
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


@app.route("/api/latest")
def api_latest():
    conn = get_conn()
    rooms = [r["room"] for r in conn.execute("SELECT DISTINCT room FROM readings")]
    latest = {}
    for room in rooms:
        row = conn.execute(
            "SELECT * FROM readings WHERE room=? ORDER BY ts DESC LIMIT 1", (room,)
        ).fetchone()
        if row:
            latest[room] = dict(row)
    conn.close()
    return jsonify(latest)


@app.route("/api/history")
def api_history():
    room = request.args.get("room")
    hours = float(request.args.get("hours", 24))
    conn = get_conn()
    rows = conn.execute(
        "SELECT ts, temp_c, humidity_pct FROM readings WHERE room=? AND ts >= datetime('now', ?) ORDER BY ts",
        (room, f"-{hours} hours"),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/alerts")
def api_alerts():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM alerts ORDER BY ts DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
