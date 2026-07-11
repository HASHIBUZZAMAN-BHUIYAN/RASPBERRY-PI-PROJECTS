# Multi-Camera NVR with Motion-Triggered Clip Storage & Web Review UI

A self-hosted, multi-camera Network Video Recorder: several USB/RTSP cameras are captured concurrently, each stream is motion-filtered in real time, confirmed events are saved as timestamped MP4 clips + thumbnails, and a Flask web UI lets you browse, filter, and play back every event across all cameras from one dashboard.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 5 (4GB+) — four independent OpenCV capture/encode threads plus a live Flask UI need the Pi 5's extra CPU headroom over a 4B+.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (8GB recommended) + active cooler | 1 |
| USB UVC webcams (or RTSP IP cameras on the LAN) | 3-4 |
| Powered USB hub (cameras draw more than the Pi's USB can supply) | 1 |
| USB 3.0 SSD (clip storage; microSD will wear out fast) | 1 |
| Status LEDs (one per camera, "recording" indicator) | 4 |
| 330 Ω resistors | 4 |

## Architecture

See [architecture.md](architecture.md) for the full diagram. In short: each camera has its own capture thread pulling frames into a small ring buffer; a per-camera worker runs background-subtraction motion detection on every Nth frame; when motion is confirmed for a sustained window, a clip-writer thread drains the ring buffer (pre-roll included) to an MP4 file and inserts a row into a shared SQLite events table (guarded by a lock/queue so four threads never write concurrently); the Flask dashboard reads that table to render a filterable event grid and streams clips back over HTTP range requests.

## Wiring / Connection Guide

| Raspberry Pi | Connects To |
|---|---|
| USB 3.0 ports (via powered hub) | Camera 1-4 (UVC webcams) |
| GPIO17 / GPIO27 / GPIO22 / GPIO23 (physical 11/13/15/16) | Status LED 1-4 (+330 Ω to GND) — lit while that camera has an active recording |
| USB 3.0 port | External SSD (clip storage, mounted at `/mnt/nvr`) |

RTSP IP cameras instead use the LAN (no GPIO wiring) — set `CAMERA_SOURCES` in `src/config.py` to RTSP URLs instead of device indices.

## Networking / Protocol

- Flask dashboard on `http://<pi-ip>:5000` — no auth by default (LAN-only tool); see Limitations for hardening notes.
- `GET /api/events?camera=&since=&limit=` — JSON event list for the grid.
- `GET /clips/<filename>` — range-request video streaming for in-browser playback.
- `GET /api/stats` — per-camera event counts and storage usage for the dashboard header.

## Setup & Run

```bash
sudo apt update && sudo apt install -y python3-pip python3-opencv ffmpeg
sudo mount /dev/sda1 /mnt/nvr   # external SSD, add to /etc/fstab for persistence
pip3 install -r requirements.txt
python3 src/nvr_recorder.py     # starts capture + motion + clip-writer threads
python3 src/dashboard_app.py    # in a second terminal/service — web review UI
```

Run both as `systemd` services in production (`nvr-recorder.service`, `nvr-dashboard.service`) so they survive reboots.

## Known Limitations / Production-Readiness Gaps

- No authentication on the dashboard — add Flask-Login or a reverse proxy with basic auth before exposing beyond a trusted LAN.
- Motion detection is frame-differencing, not object classification — swap in a TFLite model (see project 09) to cut false positives from lighting changes.
- Clip retention is manual; add a cron-driven purge job based on `/mnt/nvr` free space.

## Extension Ideas

- Add RTSP restreaming (via `ffmpeg`) so clips are viewable in VLC/Home Assistant without the web UI.
- Push a Telegram/webhook alert with the event thumbnail the moment a clip is finalized.
- Add person/vehicle classification (TFLite) to auto-tag events for faster review.
