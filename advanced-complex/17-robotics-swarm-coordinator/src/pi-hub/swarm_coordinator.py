"""
Robotics Swarm Coordinator — hub task queue, fleet monitor, REST API, and
dashboard. Assigns waypoints to polling rovers, tracks their telemetry, and
reassigns tasks if a rover goes unresponsive.
"""
import threading
import time
import uuid
from datetime import datetime
from functools import wraps

from flask import Flask, jsonify, request, render_template

import config

app = Flask(__name__, template_folder="../../dashboard/templates")

state_lock = threading.Lock()
task_queue = []             # list of {"id", "x", "y", "status", "owner"}
fleet = {}                  # rover_id -> {"x", "y", "battery_pct", "status", "last_seen", "task_id"}


def init_queue():
    for wp in config.INITIAL_WAYPOINTS:
        task_queue.append({
            "id": str(uuid.uuid4()), "x": wp["x"], "y": wp["y"],
            "status": "pending", "owner": None,
        })


def require_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("Authorization") != f"Bearer {config.API_TOKEN}":
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/api/rovers/<rover_id>/next-task")
@require_token
def api_next_task(rover_id):
    with state_lock:
        for task in task_queue:
            if task["status"] == "pending":
                task["status"] = "assigned"
                task["owner"] = rover_id
                fleet.setdefault(rover_id, {})["task_id"] = task["id"]
                return jsonify(task)
    return jsonify({}), 204


@app.route("/api/rovers/<rover_id>/telemetry", methods=["POST"])
@require_token
def api_telemetry(rover_id):
    data = request.get_json(force=True)
    with state_lock:
        fleet.setdefault(rover_id, {})
        fleet[rover_id].update({
            "x": data.get("x"), "y": data.get("y"),
            "battery_pct": data.get("battery_pct"),
            "status": data.get("status", "unknown"),
            "last_seen": datetime.now().isoformat(),
        })

        if data.get("status") == "task_complete":
            task_id = fleet[rover_id].get("task_id")
            for task in task_queue:
                if task["id"] == task_id:
                    task["status"] = "complete"

    return jsonify({"status": "ok"})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/fleet")
def api_fleet():
    with state_lock:
        return jsonify(fleet)


@app.route("/api/tasks")
def api_tasks():
    with state_lock:
        return jsonify(task_queue)


def fleet_monitor_loop():
    while True:
        now = datetime.now()
        with state_lock:
            for rover_id, info in fleet.items():
                last_seen = info.get("last_seen")
                if not last_seen:
                    continue
                age = (now - datetime.fromisoformat(last_seen)).total_seconds()
                if age > config.ROVER_TIMEOUT_SECONDS:
                    task_id = info.get("task_id")
                    for task in task_queue:
                        if task["id"] == task_id and task["status"] == "assigned":
                            print(f"Rover {rover_id} unresponsive ({age:.0f}s) — reassigning task {task_id}")
                            task["status"] = "pending"
                            task["owner"] = None
        time.sleep(config.FLEET_CHECK_INTERVAL_SECONDS)


def main():
    init_queue()
    threading.Thread(target=fleet_monitor_loop, daemon=True).start()
    print("Swarm coordinator running.")
    app.run(host="0.0.0.0", port=config.API_PORT, threaded=True)


if __name__ == "__main__":
    main()
