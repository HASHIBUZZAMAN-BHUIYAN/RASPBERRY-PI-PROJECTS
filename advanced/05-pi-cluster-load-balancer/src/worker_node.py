#!/usr/bin/env python3
"""
Pi Cluster Load-Balancing Demo - Worker Node
---------------------------------------------------
Runs on each worker Pi in the cluster. Exposes a deliberately
CPU-heavy /work endpoint (standing in for real batch work) and a
/health endpoint the load balancer polls to track this node's current
load. Lights a GPIO LED while a job is in flight.

Wiring (BCM numbering):
    GPIO17 -> "Busy" LED (lit while processing a job)

Run with: python3 worker_node.py --port 6000
"""
import argparse
import threading

from flask import Flask, jsonify, request
from gpiozero import LED

BUSY_LED_PIN = 17

app = Flask(__name__)
busy_led = LED(BUSY_LED_PIN)

active_jobs = 0
active_jobs_lock = threading.Lock()


def count_primes_up_to(limit):
    """Deliberately unoptimized prime sieve -- a stand-in CPU-bound
    'unit of work' so cluster load is easy to see and reason about."""
    is_prime = [True] * (limit + 1)
    is_prime[0:2] = [False, False]
    for n in range(2, int(limit ** 0.5) + 1):
        if is_prime[n]:
            for multiple in range(n * n, limit + 1, n):
                is_prime[multiple] = False
    return sum(is_prime)


@app.route("/health")
def health():
    with active_jobs_lock:
        return jsonify({"active_jobs": active_jobs})


@app.route("/work", methods=["POST"])
def work():
    global active_jobs
    body = request.get_json(force=True) or {}
    limit = int(body.get("limit", 100000))

    with active_jobs_lock:
        active_jobs += 1
        if active_jobs == 1:
            busy_led.on()

    try:
        prime_count = count_primes_up_to(limit)
    finally:
        with active_jobs_lock:
            active_jobs -= 1
            if active_jobs == 0:
                busy_led.off()

    return jsonify({"limit": limit, "prime_count": prime_count})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=6000)
    args = parser.parse_args()
    app.run(host="0.0.0.0", port=args.port, threaded=True)
