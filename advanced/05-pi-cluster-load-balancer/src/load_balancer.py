#!/usr/bin/env python3
"""
Pi Cluster Load-Balancing Demo - Load Balancer
------------------------------------------------------
Runs on the balancer Pi. Polls each worker's /health endpoint on a
background thread and forwards incoming /work requests to whichever
worker currently has the fewest active jobs (least-connections
strategy), rather than blind round-robin.

No GPIO on this node -- only the workers have busy-indicator LEDs.
"""
import threading
import time

import requests
from flask import Flask, jsonify, request

# Fill in each worker Pi's LAN address here.
WORKER_ADDRESSES = [
    "http://192.168.1.101:6000",  # worker 1 -- replace with your actual IPs
    "http://192.168.1.102:6000",  # worker 2
    "http://192.168.1.103:6000",  # worker 3
]

HEALTH_POLL_INTERVAL = 2  # seconds

app = Flask(__name__)

# worker_address -> last known active_jobs count (None if unreachable)
worker_load = {addr: None for addr in WORKER_ADDRESSES}


def poll_health_loop():
    """Runs forever on a background thread, keeping worker_load fresh
    so routing decisions reflect near-real-time load."""
    while True:
        for addr in WORKER_ADDRESSES:
            try:
                resp = requests.get(f"{addr}/health", timeout=2)
                worker_load[addr] = resp.json()["active_jobs"]
            except requests.RequestException:
                worker_load[addr] = None  # treat as unreachable, deprioritize
        time.sleep(HEALTH_POLL_INTERVAL)


def pick_least_loaded_worker():
    reachable = {addr: load for addr, load in worker_load.items() if load is not None}
    if not reachable:
        return None
    return min(reachable, key=reachable.get)


@app.route("/work", methods=["POST"])
def dispatch_work():
    worker = pick_least_loaded_worker()
    if worker is None:
        return jsonify({"error": "no workers available"}), 503

    try:
        resp = requests.post(f"{worker}/work", json=request.get_json(force=True), timeout=30)
        result = resp.json()
        result["handled_by"] = worker
        return jsonify(result)
    except requests.RequestException as err:
        return jsonify({"error": f"worker {worker} failed: {err}"}), 502


@app.route("/cluster-status")
def cluster_status():
    return jsonify(worker_load)


if __name__ == "__main__":
    threading.Thread(target=poll_health_loop, daemon=True).start()
    print(f"Load balancer routing across {len(WORKER_ADDRESSES)} workers.")
    app.run(host="0.0.0.0", port=5000, threaded=True)
