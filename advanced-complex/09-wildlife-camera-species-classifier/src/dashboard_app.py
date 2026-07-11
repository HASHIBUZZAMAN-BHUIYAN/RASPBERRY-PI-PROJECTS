"""Flask dashboard — species tally, activity-by-hour, and sighting review."""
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


@app.route("/api/tally")
def api_tally():
    conn = get_conn()
    rows = conn.execute(
        "SELECT species, COUNT(*) c FROM sightings GROUP BY species ORDER BY c DESC"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/sightings")
def api_sightings():
    species = request.args.get("species")
    hours = float(request.args.get("hours", 168))
    query = "SELECT * FROM sightings WHERE ts >= datetime('now', ?)"
    params = [f"-{hours} hours"]
    if species:
        query += " AND species = ?"
        params.append(species)
    query += " ORDER BY ts DESC LIMIT 100"

    conn = get_conn()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/sightings/<path:filename>")
def serve_image(filename):
    return send_from_directory(config.IMAGES_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
