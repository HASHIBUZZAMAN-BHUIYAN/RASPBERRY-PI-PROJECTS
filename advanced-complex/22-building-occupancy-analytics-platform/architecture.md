# Architecture — Building Occupancy Analytics Platform

## Diagram

```
Camera zone 1 (RTSP/USB) ─┐
Camera zone 2 (RTSP/USB) ─┼─> occupancy_workers.py (one thread per zone)
Camera zone N (RTSP/USB) ─┘        │  TFLite person detection @ 2-5fps
                                    │  + simple centroid tracking (dwell time)
                                    v
                          InfluxDB (bucket: occupancy)
                                    │
                                    v
                          api_server.py (FastAPI/Flask REST)
                                    │
                                    v
                          Flask dashboard (heatmap + utilization charts)
```

## Component Roles

| Component | Role |
|---|---|
| Per-zone detection worker | Runs person detection at a deliberately low frame rate (occupancy counting doesn't need 30fps) to keep multi-zone CPU load manageable on a single Pi |
| Centroid tracker | Cheap frame-to-frame matching of detected person boxes to estimate dwell time per zone without full re-identification |
| InfluxDB | Time-series store for per-zone counts, queried both for "current" (last point) and historical aggregation |
| REST API | Read/write separation: ingestion (write) requires a token since it's meant only for the local worker processes; reads are open on the trusted LAN for the dashboard and any facilities-team integrations |
| Flask dashboard | Visual layer — occupancy heatmap (color intensity per zone) and utilization-over-time charts |

## Data Flow

1. Each zone's worker thread pulls frames from its camera at a throttled rate, runs the TFLite person detector, and gets a set of bounding boxes for that frame.
2. A simple centroid tracker matches boxes across consecutive frames (nearest-centroid within a distance threshold) to assign persistent-enough IDs *within a zone* for dwell-time estimation — these IDs are ephemeral and zone-local, not identity in any biometric sense.
3. Each interval (e.g. every 10 seconds), the worker computes the current person count and average dwell time for the zone and writes a point to InfluxDB.
4. The REST API's ingestion endpoint is called by the workers themselves (loopback, same host) with a token; external reads (dashboard, integrations) query InfluxDB via the API's read endpoints without needing that token on a trusted LAN.
5. The dashboard polls `/api/v1/occupancy/current` for the live heatmap and `/api/v1/occupancy/history` for trend charts.

## Concurrency Notes

Each camera zone gets its own worker thread (or process, for cameras that need more isolation from a crashing decode pipeline) — CPU contention across zones is the primary scaling constraint on a single Pi 5, which is why the frame rate is deliberately throttled per zone rather than run flat-out. The REST API and dashboard are separate processes reading only from InfluxDB, decoupled from the detection hot path entirely.
