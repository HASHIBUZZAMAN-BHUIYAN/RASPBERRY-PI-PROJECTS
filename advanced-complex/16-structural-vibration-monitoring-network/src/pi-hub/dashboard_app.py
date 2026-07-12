"""Flask dashboard — per-node vibration feature trends and alert timeline."""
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


@app.route("/api/readings")
def api_readings():
    node_id = request.args.get("node_id")
    hours = float(request.args.get("hours", 6))
    conn = get_conn()
    if node_id:
        rows = conn.execute(
            "SELECT * FROM readings WHERE node_id=? AND ts >= datetime('now', ?) ORDER BY ts",
            (node_id, f"-{hours} hours"),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM readings ORDER BY ts DESC LIMIT 100"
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
