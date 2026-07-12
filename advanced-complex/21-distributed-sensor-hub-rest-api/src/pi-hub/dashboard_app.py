"""
Distributed Sensor Hub — companion Flask dashboard.

Reads sensor_hub.db directly (read-only) rather than going through the
REST API's auth, since it runs on the same trusted host. Kept as a
separate process/port from the FastAPI service.
"""
import sqlite3

from flask import Flask, jsonify, render_template

import config

app = Flask(__name__, template_folder="../../dashboard/templates")


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/recent")
def api_recent():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM readings ORDER BY ts DESC LIMIT 100").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
