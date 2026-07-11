# Distributed License-Plate Recognition Pipeline (Pi Cluster)

A camera-equipped coordinator Pi captures frames at a gate/entrance and distributes plate-recognition work across a small cluster of worker Pis over a REST work queue, aggregating recognized plates into a shared database with a live dashboard — scaling OCR throughput horizontally instead of relying on one board's CPU.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board, Pi cluster)
**Boards:**
- **Coordinator Pi (Pi 5)** — this repo's lead device: owns the camera, runs plate detection (cheap contour/edge-based candidate localization), dispatches candidate plate crops to workers via a REST job queue, aggregates OCR results, drives the gate servo, and serves the dashboard.
- **Worker Pis (Pi 4B+, x2+)** — pull jobs from the coordinator's queue, run Tesseract OCR on the plate crop, and POST the result back. Identical code runs on each worker.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (coordinator) | 1 |
| Raspberry Pi 4B+ (worker) | 2+ |
| Pi Camera Module 3 (on coordinator) | 1 |
| Servo motor (gate barrier, on coordinator) | 1 |
| Status LEDs | 2 |

## Architecture

See [architecture.md](architecture.md). Data flow: the coordinator continuously captures frames and runs a fast candidate-region step (contour/aspect-ratio filtering) to find plate-shaped regions, avoiding sending every frame's worth of work to the cluster; each candidate crop is POSTed to a shared in-memory job queue on the coordinator; worker Pis long-poll `GET /api/jobs/next`, run Tesseract OCR locally, and `POST /api/jobs/<id>/result` back; the coordinator applies a simple plate-format regex validator to the OCR text, and on a valid, allow-listed plate, actuates the gate servo; every attempt (raw OCR text, validated plate, worker that processed it, gate action) is logged to SQLite; a Flask dashboard shows the log, an allow-list editor, and per-worker throughput stats.

## Wiring / Connection Guide

| Coordinator Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI camera port | — | Camera Module ribbon cable |
| GPIO18 (PWM) | 12 | Gate servo signal |
| GPIO23 | 16 | Access-granted LED |
| GPIO24 | 18 | Access-denied LED |

Worker Pis: N/A — no GPIO wiring, compute-only nodes (network + power only).

## Networking / Protocol

- Coordinator REST API on `http://<coordinator-ip>:5000`:
  - `GET /api/jobs/next` — worker long-polls for the next plate-crop job (base64 JPEG).
  - `POST /api/jobs/<job_id>/result` — worker posts back `{"text": "...", "worker_id": "..."}`.
  - `GET /api/log` — dashboard reads recognition history.
  - `GET /api/workers` — per-worker job counts/throughput.
- Shared secret token (`.env`) required on both job-fetch and result-post endpoints so only known workers can participate.

## Setup & Deployment (in order)

```bash
# 1. Coordinator Pi
sudo apt install -y python3-opencv python3-picamera2
pip3 install -r requirements.txt
cp src/pi-coordinator/.env.example src/pi-coordinator/.env   # set WORKER_TOKEN, allow-list path
python3 src/pi-coordinator/coordinator.py    # camera + candidate detection + job queue + gate + dashboard

# 2. Each worker Pi
sudo apt install -y tesseract-ocr
pip3 install -r requirements.txt
cp src/pi-worker/.env.example src/pi-worker/.env   # set COORDINATOR_HOST, WORKER_TOKEN, WORKER_ID
python3 src/pi-worker/worker.py
```

## Known Limitations / Production-Readiness Gaps

- The job queue is in-memory on the coordinator — a coordinator restart drops any in-flight jobs (acceptable here since jobs are cheap to regenerate from the next frame, but not acceptable for higher-stakes work).
- Candidate-region detection is classical CV (contours/aspect ratio), not a trained plate detector — works well for a fixed camera angle/distance but needs re-tuning (or a proper detector model) for varied installs.
- No mutual TLS between coordinator and workers — the shared token is adequate for a trusted LAN cluster only.

## Extension Ideas

- Replace the classical candidate-region step with a lightweight TFLite plate-detector model for better accuracy across lighting/angles.
- Add worker auto-discovery (mDNS) so new worker Pis join the cluster without manual `COORDINATOR_HOST` configuration.
- Persist the job queue in SQLite so in-flight jobs survive a coordinator restart.
