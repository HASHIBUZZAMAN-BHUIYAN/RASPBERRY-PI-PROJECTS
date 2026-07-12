# Architecture — Predictive Maintenance Vibration Monitor

## Diagram

```
ADXL345 (vibration) ─┐
ADS1115 + SCT-013 (current) ─┼─(I2C)─> feature_sampler.py ─> feature vector (per window)
DS18B20 (temperature) ─┘  (1-Wire)                                   │
                                                                       v
                                                        InfluxDB (bucket: predictive_maintenance)
                                                                       │
                                                                       v
                                                          anomaly_monitor.py
                                                          IsolationForest (scikit-learn)
                                                          trained on healthy-baseline window
                                                                       │
                                          ┌────────────────────────────┼────────────────────────────┐
                                          v                                                           v
                                  health score (0-100) -> InfluxDB                       sustained anomaly -> webhook (ticket)
                                                                       │
                                                                       v
                                                          Flask dashboard + REST API
```

## Component Roles

| Component | Role |
|---|---|
| `feature_sampler.py` | Converts raw sensor signals into a compact, ML-ready feature vector per time window (FFT-derived vibration features + current RMS + temperature) |
| InfluxDB | Stores both raw feature vectors and the derived health score over time — one system for both engineering-level spectral review and the anomaly-detection pipeline |
| `anomaly_monitor.py` | Owns the scikit-learn `IsolationForest` model: (re)training against a healthy-baseline window, and scoring each new feature vector against it |
| Health score | IsolationForest's anomaly score rescaled to 0-100 for a human-readable trend; sustained low scores (multiple consecutive windows) trigger the webhook, avoiding single-noisy-reading false tickets |
| Webhook | Opens a maintenance ticket in whatever system the receiving endpoint represents (e.g. a CMMS integration) — decoupled from the detection logic itself |
| Flask dashboard/API | Read layer over InfluxDB for health-score trends, raw feature charts, and ticket history |

## Data Flow

1. `feature_sampler.py` samples the accelerometer over a rolling window (e.g. 2 seconds), computes an FFT, and extracts dominant frequency, harmonic energy ratios (a bearing/gear-mesh fault signature check), and RMS vibration; it also samples the current sensor (RMS over a mains cycle, same technique as project 02) and the DS18B20 temperature.
2. The combined feature vector for that window is written to InfluxDB.
3. `anomaly_monitor.py` runs independently, polling InfluxDB for new feature vectors, scoring each against the currently loaded `IsolationForest` model (persisted to disk via `joblib`), and writing the resulting health score back to InfluxDB.
4. If the health score stays below `ANOMALY_SCORE_THRESHOLD` for `MIN_CONSECUTIVE_ANOMALOUS_WINDOWS` in a row, a webhook POST fires with the current feature vector and score attached for triage context.
5. `POST /api/v1/retrain` (token-authenticated) re-fits the model against the most recent N days of InfluxDB data — intended to be called deliberately after confirming the machine has been running healthy, not automatically.
6. The dashboard queries InfluxDB for health-score trend and raw feature charts, and reads a small SQLite/InfluxDB-backed ticket log for history.

## Concurrency Notes

`feature_sampler.py` and `anomaly_monitor.py` run as two independent processes, communicating only through InfluxDB — this means the anomaly-detection/scoring logic (which includes model loading and a heavier scikit-learn inference call) can be restarted, upgraded, or briefly paused without ever interrupting continuous raw sensor sampling, which is the process most important to never miss data.
