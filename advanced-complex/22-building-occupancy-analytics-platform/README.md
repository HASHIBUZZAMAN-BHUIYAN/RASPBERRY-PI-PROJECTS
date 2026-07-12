# Building Occupancy & Space-Utilization Analytics Platform

A production-grade, single-Pi space-utilization system: multiple RTSP/USB cameras covering different rooms/zones run real-time person-counting and dwell-time tracking, results are stored as a time series in InfluxDB, and a REST API + Grafana-style dashboard give facilities teams occupancy heatmaps and utilization reports without any per-person identity tracking (counts and zone occupancy only, no face recognition).

## Difficulty & Board

**Tier:** Advanced-Complex (single-board flagship)
**Board:** Raspberry Pi 5 (8GB) — running person-detection inference across multiple camera streams concurrently is genuinely CPU/NPU-intensive; the Pi 5 is the minimum viable board for more than one or two zones in real time.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (8GB) | 1 |
| RTSP IP cameras (or USB webcams) covering different zones/rooms | 3-6 |
| USB SSD (InfluxDB storage) | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: one capture+detection thread per camera runs a lightweight person detector (TFLite MobileNet-SSD) on a throttled frame rate (2-5 fps is plenty for occupancy counting, unlike security use cases needing full motion capture); each zone's detector emits an instantaneous person count plus simple centroid-tracking-based dwell time; counts are written to InfluxDB every interval; a REST API (token-authenticated for write, open for read on the LAN) exposes current + historical occupancy per zone; a Flask dashboard renders a live occupancy heatmap across zones and a utilization-over-time chart per zone.

## Wiring / Connection Guide

N/A — camera-based, software-only project. Cameras connect via CSI (for a directly-attached Pi camera) or over the network (RTSP IP cameras); no GPIO wiring involved.

## Networking / Protocol

- REST API on `http://<pi-ip>:8000`, bearer-token write auth (`.env`), open reads on the trusted LAN.
- `GET /api/v1/occupancy/current` — current person count per zone.
- `GET /api/v1/occupancy/history?zone=&hours=` — historical occupancy time series.
- `POST /api/v1/occupancy/ingest` — internal endpoint the capture workers use to push counts (token-authenticated, same-host only by convention).
- Flask dashboard on `http://<pi-ip>:5000`.

## Setup & Deployment

```bash
sudo apt install -y python3-opencv
pip3 install -r requirements.txt
cp .env.example .env   # set API_TOKEN, INFLUX_TOKEN
# install InfluxDB 2.x (see project 02's README for the same install steps)

# Configure CAMERA_ZONES in src/config.py (RTSP URLs or USB device indices per zone)
python3 src/occupancy_workers.py   # one detection worker thread per camera zone
python3 src/api_server.py          # REST API, separate terminal
python3 src/dashboard_app.py       # dashboard, separate terminal
```

## Known Limitations / What Would Be Needed for Production

- Person counting via a single overhead/wall-mounted camera per zone will double-count or miss people at zone boundaries or in dense crowds — a production deployment for high-occupancy spaces would want camera placement review and possibly stereo/depth sensing.
- No cross-zone person re-identification (by design, for privacy) — "total building occupancy" is a sum of zone counts, not a deduplicated headcount, so someone walking between two zones' camera views briefly could be counted in both.
- TFLite MobileNet-SSD is fast but not the most accurate detector — a production install processing fewer zones could afford a larger, more accurate model.

## Extension Ideas

- Add zone-transition detection (leaving zone A, entering zone B within N seconds) to approximate real headcount deduplication without identity tracking.
- Export daily/weekly space-utilization reports (CSV/PDF) for facilities planning.
- Integrate with the energy-monitoring project (02) to correlate HVAC/lighting load against actual occupancy for efficiency recommendations.
