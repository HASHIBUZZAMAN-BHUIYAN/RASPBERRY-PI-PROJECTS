# Architecture — Structural Vibration Monitoring Network

## Diagram

```
ADXL345 (node 1) ─> FFT + feature extraction ─┐
ADXL345 (node 2) ─> FFT + feature extraction ─┼─(MQTT publish: vibration/<node_id>/spectrum)─> Mosquitto broker (hub)
ADXL345 (node N) ─> FFT + feature extraction ─┘                                                          │
                                                                                                           v
                                                                                          baseline_monitor.py (hub)
                                                                                                           │
                                                                    ┌──────────────────────────────────────┼──────────────────────────────────────┐
                                                                    v                                                                               v
                                                        per-node baseline (EMA mean/std)                                              SQLite (vibration.db)
                                                                    │                                                                               │
                                                                    v                                                                               v
                                                        deviation check (sigma threshold)                                          Flask dashboard (per-node
                                                                    │                                                                trend + alerts)
                                                                    v
                                                        alert logged / (optional) notification
```

## Component Roles

| Component | Role |
|---|---|
| Vibration node (FFT on-device) | Computes the FFT and extracts a compact feature vector locally rather than shipping raw waveform data — keeps MQTT bandwidth low and avoids overloading the hub with continuous signal processing for many nodes |
| Mosquitto broker | Central bus for all node spectral summaries |
| `baseline_monitor.py` | Maintains an exponential moving average + variance per node per feature, forming a live, self-adjusting "normal" baseline; flags sustained deviations |
| SQLite (`vibration.db`) | Every reading (feature vector) and every deviation alert, timestamped per node |
| Flask dashboard | Per-node feature trend charts and an alert timeline |

## Data Flow

1. Each node samples its ADXL345 at a fixed rate (e.g. 200Hz) over a rolling ~1-2 second window, computes an FFT, and extracts: dominant frequency, peak magnitude, and RMS energy.
2. That 3-value feature vector (not the raw waveform) is published to `vibration/<node_id>/spectrum` every few seconds.
3. `baseline_monitor.py` updates a per-node, per-feature exponential moving average and variance on each new reading (a classic streaming baseline, no need to store full history to compute it).
4. Each new reading's z-score against that per-node baseline is computed; if any feature's z-score exceeds `DEVIATION_SIGMA` for `MIN_CONSECUTIVE_READINGS` in a row, an alert is logged.
5. All readings and alerts are persisted to `vibration.db`; the dashboard queries it for per-node historical trend charts and a combined alert timeline.

## Concurrency Notes

Each vibration node runs a simple single-threaded sample-FFT-publish loop — FFT computation on a short window is cheap enough even on a Pi Zero 2 W to keep up with a several-second publish interval. The hub's `baseline_monitor.py` updates baselines synchronously in its MQTT `on_message` callback (cheap streaming statistics, no threading needed) and writes to SQLite via a single connection.
