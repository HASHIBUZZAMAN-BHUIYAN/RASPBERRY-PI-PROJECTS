"""Flask dashboard + REST API — live readings, history, and dosing log."""
import sqlite3

from flask import Flask, jsonify, request, render_template

import config

app = Flask(__name__, template_folder="../dashboard/templates")


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/v1/water-quality/current")
def current():
    conn = get_conn()
    row = conn.execute("SELECT * FROM readings ORDER BY ts DESC LIMIT 1").fetchone()
    conn.close()
    return jsonify(dict(row) if row else {})


@app.route("/api/v1/water-quality/history")
def history():
    hours = request.args.get("hours", "24")
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM readings WHERE ts >= datetime('now', ?) ORDER BY ts",
        (f"-{hours} hours",),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/v1/dosing-log")
def dosing_log():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM actions ORDER BY ts DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
