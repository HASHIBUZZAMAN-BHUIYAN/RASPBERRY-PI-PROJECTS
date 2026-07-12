# Predictive Maintenance Monitor for Rotating Machinery

A production-grade single-Pi industrial IoT system: an accelerometer, clamp-on current sensor, and temperature probe on a motor/pump/fan continuously feed an FFT-based signal-processing pipeline plus a scikit-learn anomaly-detection model trained on the machine's own healthy-operation baseline; detected anomalies open a maintenance ticket via an outbound webhook, and a Grafana-style dashboard shows spectral trends and health-score history over time.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board flagship)
**Board:** Raspberry Pi 5 — continuous FFT processing plus periodic scikit-learn inference on top of InfluxDB writes benefits from the Pi 5's extra headroom over sustained operation.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 | 1 |
| ADXL345 accelerometer (I2C, mounted on the machine's bearing housing) | 1 |
| SCT-013 clamp-on current sensor (via ADS1115 ADC) | 1 |
| DS18B20 temperature probe (bearing/housing temperature) | 1 |
| USB SSD (InfluxDB storage) | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: a sampler reads the accelerometer at a fixed rate over rolling windows and computes FFT-derived features (dominant frequency, harmonic energy ratios, RMS), alongside motor current RMS and bearing temperature; all three feed a per-window feature vector written to InfluxDB; a background training job periodically fits (or the operator manually triggers a fit of) a scikit-learn `IsolationForest` on a window of known-healthy historical data to establish what "normal" looks like across all features jointly (catching combined anomalies a single-metric threshold would miss — e.g. slightly elevated vibration AND slightly elevated current together, each individually within range); each new feature vector is scored against that model, and a sustained anomaly score triggers a webhook POST to open a maintenance ticket; a Flask dashboard shows the health-score trend, feature spectral charts, and ticket history.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA) / GPIO3 (SCL) | 3 / 5 | ADXL345 + ADS1115 (shared I2C bus, different addresses) |
| GPIO4 | 7 | DS18B20 data (1-Wire, 4.7kΩ pull-up) |
| ADS1115 A0 | — | SCT-013 current sensor (through burden resistor + bias network) |

## Networking / Protocol

- InfluxDB on `localhost:8086` (bucket `predictive_maintenance`).
- Flask dashboard + REST API on `http://<pi-ip>:5000`.
- `GET /api/v1/health-score/current` and `/history?hours=` — anomaly health score over time.
- `POST /api/v1/retrain` — token-authenticated, triggers a re-fit of the baseline model from the most recent N days of data (use only after confirming the machine is currently healthy).
- Webhook POST to `.env`'s `TICKET_WEBHOOK_URL` on a sustained anomaly.

## Setup & Deployment

```bash
sudo raspi-config nonint do_i2c 0
sudo raspi-config nonint do_onewire 0
pip3 install -r requirements.txt
cp .env.example .env   # set INFLUX_TOKEN, TICKET_WEBHOOK_URL, API_TOKEN
# install InfluxDB 2.x (see project 02's README for the same install steps)

python3 src/feature_sampler.py     # accelerometer/current/temp sampling + feature extraction + InfluxDB writes
python3 src/anomaly_monitor.py     # loads/retrains the IsolationForest model, scores new features, fires webhook
python3 src/dashboard_app.py       # dashboard + REST API, separate terminal
```

Run an initial baseline collection period (recommended: several days of confirmed-healthy operation) before the first model fit, or anomaly scores won't be meaningful yet.

## Known Limitations / What Would Be Needed for Production

- The IsolationForest baseline must be (re)trained on genuinely healthy operation — training on data that already includes a developing fault will normalize that fault into the baseline. A production rollout needs a documented "confirmed healthy" collection window before each (re)training.
- Single accelerometer per machine gives one mounting point's perspective — multi-axis or multi-point sensing would catch a wider range of fault modes (e.g. misalignment vs. bearing wear look different from different mount points).
- No remaining-useful-life (RUL) regression in this build, only anomaly detection — a full predictive-maintenance product would add a trained RUL model once enough historical failure data exists.

## Extension Ideas

- Add a RUL regression model once sufficient failure-to-history data has been collected from this or similar machines.
- Correlate anomaly onset with maintenance records (last lubrication, last bearing replacement) to build a more actionable root-cause hint into the ticket.
- Add multiple machines to one dashboard for a fleet-wide predictive-maintenance view.
