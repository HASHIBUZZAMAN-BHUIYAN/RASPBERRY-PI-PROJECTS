# Pi Cluster Load-Balancing Demo

A small physical compute cluster: one Raspberry Pi acts as a load balancer, distributing incoming HTTP work requests (a deliberately CPU-heavy prime-counting task, standing in for any real workload) across several worker Pis using a least-connections strategy — with each worker's onboard LED lighting up whenever it's actively crunching a job, so you can *see* the load spreading across boards in real time.

## Difficulty & Board

**Tier:** Advanced
**Board:** 4x Raspberry Pi 4B+ (1 load balancer + 3 workers, expandable) — this is inherently a multi-board project; the 4B+ is the natural choice since a cluster demo is about *distributing* work across many modest nodes rather than needing one powerful node, and 4B+ boards are cheaper to multiply.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) — 1 load balancer + 3+ workers | 4+ |
| Network switch (or router with enough LAN ports) | 1 |
| Ethernet cables | 4+ |
| LED (per worker Pi, "busy" indicator) | 1 per worker |
| 330 Ω resistor | 1 per worker |

## Wiring / Connection Guide

Networking: every Pi (balancer + all workers) connects to the same LAN
switch over Ethernet (recommended over Wi-Fi for consistent low-latency
cluster traffic).

Per **worker** Pi (the balancer Pi needs no GPIO wiring):

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | "Busy" LED anode (through 330 Ω) — lit while processing a job |
| GND | 6 | LED cathode |

## How It Works

Each worker Pi runs `src/worker_node.py`, a tiny Flask service exposing `POST /work` (which does a deliberately expensive prime-counting computation up to a given limit — a stand-in for "real work" like image processing or a batch job) and `GET /health` (reporting current active-job count). The balancer Pi runs `src/load_balancer.py`, which holds a list of worker addresses, tracks each worker's current in-flight job count via periodic health polling, and forwards each incoming client request to whichever worker currently has the fewest active jobs (a simple **least-connections** load-balancing strategy) rather than blind round-robin, so faster/less-loaded workers naturally pick up more work. On each worker, the busy LED lights for the duration of the job, giving an immediate physical demonstration of how work is spreading (or not) across the cluster as you throw concurrent requests at the balancer.

## Setup & Run

```bash
# On each WORKER Pi:
sudo apt update && sudo apt install -y python3-pip
pip3 install -r requirements.txt
python3 src/worker_node.py --port 6000

# On the BALANCER Pi, edit WORKER_ADDRESSES near the top of
# src/load_balancer.py with each worker's LAN IP:port, then:
pip3 install -r requirements.txt
python3 src/load_balancer.py

# From any machine on the LAN, send test load through the balancer:
curl -X POST http://<balancer-ip>:5000/work -d '{"limit": 200000}' -H "Content-Type: application/json"
```

Fire several `curl` requests concurrently (or a small load-testing script)
at the balancer and watch the busy LEDs light up on different workers.

## Possible Extensions

- Swap the custom Python balancer for a production-grade one (HAProxy/Nginx) fronting the same worker pool, and compare behavior.
- Add automatic worker health/failure detection so a crashed worker is pulled out of rotation automatically.
- Containerize the worker app with Docker and turn the cluster into a small Docker Swarm/K3s cluster for a more realistic orchestration demo.
