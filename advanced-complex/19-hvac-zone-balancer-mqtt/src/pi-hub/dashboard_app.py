"""Flask dashboard — per-zone temperature/damper trend and equipment log."""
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


@app.route("/api/zones")
def api_zones():
    conn = get_conn()
    latest = {}
    for zone in config.ZONE_SETPOINTS_C:
        row = conn.execute(
            "SELECT * FROM zone_readings WHERE zone=? ORDER BY ts DESC LIMIT 1", (zone,)
        ).fetchone()
        if row:
            latest[zone] = dict(row)
            latest[zone]["setpoint_c"] = config.ZONE_SETPOINTS_C[zone]
    conn.close()
    return jsonify(latest)


@app.route("/api/equipment-log")
def api_equipment_log():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM equipment_log ORDER BY ts DESC LIMIT 30").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
