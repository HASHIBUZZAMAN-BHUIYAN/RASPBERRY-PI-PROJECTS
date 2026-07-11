"""Flask dashboard — cross-satellite event timeline."""
import sqlite3

from flask import Flask, jsonify, send_from_directory, render_template

import config

app = Flask(__name__, template_folder="../../dashboard/templates")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/events")
def api_events():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM events ORDER BY ts DESC LIMIT 100").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/snapshots/<path:filename>")
def serve_snapshot(filename):
    return send_from_directory(config.SNAPSHOTS_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
