"""Flask analytics dashboard + manual override endpoint (runs on the hub Pi)."""
import json
import sqlite3

import paho.mqtt.publish as mqtt_publish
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


@app.route("/api/events")
def api_events():
    hours = float(request.args.get("hours", 24))
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM events WHERE ts >= datetime('now', ?) ORDER BY ts DESC LIMIT 200",
        (f"-{hours} hours",),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/override", methods=["POST"])
def api_override():
    data = request.get_json(force=True)
    room, device, payload = data.get("room"), data.get("device"), data.get("payload")
    if not room or not device or payload is None:
        return jsonify({"error": "room, device, and payload are required"}), 400

    topic = f"home/{room}/{device}/set"
    mqtt_publish.single(
        topic, json.dumps(payload), hostname=config.MQTT_HOST, port=config.MQTT_PORT,
        auth={"username": config.MQTT_USERNAME, "password": config.MQTT_PASSWORD},
    )
    return jsonify({"status": "published", "topic": topic})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
