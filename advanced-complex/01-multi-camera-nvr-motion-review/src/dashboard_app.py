"""
Multi-Camera NVR — Flask web review UI.

Reads the SQLite events database written by nvr_recorder.py (WAL mode allows
concurrent reads while the recorder writes) and serves an event grid plus
clip/thumbnail streaming.
"""
import os
import sqlite3

from flask import Flask, jsonify, request, send_from_directory, render_template

import config

app = Flask(__name__, template_folder="../dashboard/templates")


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/events")
def api_events():
    camera = request.args.get("camera")
    since = request.args.get("since")
    limit = int(request.args.get("limit", 100))

    query = "SELECT * FROM events WHERE 1=1"
    params = []
    if camera:
        query += " AND camera = ?"
        params.append(camera)
    if since:
        query += " AND started_at >= ?"
        params.append(since)
    query += " ORDER BY started_at DESC LIMIT ?"
    params.append(limit)

    conn = get_conn()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/stats")
def api_stats():
    conn = get_conn()
    rows = conn.execute(
        "SELECT camera, COUNT(*) as event_count FROM events GROUP BY camera"
    ).fetchall()
    conn.close()

    usage_bytes = sum(
        os.path.getsize(os.path.join(config.STORAGE_DIR, f))
        for f in os.listdir(config.STORAGE_DIR)
        if f.endswith(".mp4")
    ) if os.path.isdir(config.STORAGE_DIR) else 0

    return jsonify({
        "per_camera": [dict(r) for r in rows],
        "storage_used_mb": round(usage_bytes / (1024 * 1024), 1),
    })


@app.route("/clips/<path:filename>")
def serve_clip(filename):
    # send_from_directory supports HTTP range requests natively for video seek
    return send_from_directory(config.STORAGE_DIR, filename, conditional=True)


if __name__ == "__main__":
    app.run(host=config.DASHBOARD_HOST, port=config.DASHBOARD_PORT, threaded=True)
