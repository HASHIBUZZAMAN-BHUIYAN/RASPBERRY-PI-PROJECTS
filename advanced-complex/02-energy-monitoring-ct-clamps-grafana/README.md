# Real-Time Whole-House Energy Monitor (CT Clamps + InfluxDB + Grafana)

Non-invasive current-transformer clamps on each breaker feed a multiplexed ADC; the Pi samples all circuits in real time, computes true RMS power per circuit, writes it to InfluxDB, and a Grafana dashboard shows live and historical whole-house + per-circuit power draw with cost estimation.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 4B+ — the sampling loop is I/O- rather than CPU-bound, but a 4B+ comfortably runs InfluxDB + Grafana alongside the sampler.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (2GB+) | 1 |
| ADS1115 16-bit I2C ADC (4 channels each) | 2 |
| Non-invasive CT clamps (SCT-013-030, with burden resistor) | 8 |
| AC voltage reference module (ZMPT101B, for real power / power factor) | 1 |
| Breadboard + jumper wires | — |
| USB SSD (for InfluxDB storage) | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: 8 CT clamps → 2x ADS1115 (I2C addresses 0x48 / 0x49) → sampler process computes RMS current per channel at ~1kHz burst sampling, combines with the shared AC voltage reference for real power and power factor → writes one InfluxDB point per circuit per second → Grafana (provisioned dashboard JSON included) queries InfluxDB directly for live gauges and historical graphs → a separate alert-checker polls InfluxDB for circuits exceeding a configurable threshold and posts to a webhook.

## Wiring / Connection Guide

| Raspberry Pi | Connects To |
|---|---|
| GPIO2 (SDA) / GPIO3 (SCL), physical 3/5 | ADS1115 #1 & #2 SDA/SCL (shared I2C bus, different addresses) |
| 3.3V / GND | ADS1115 VDD/GND, ZMPT101B VCC/GND |
| ADS1115 #1 A0-A3 | CT clamps 1-4 (through burden resistor + bias network) |
| ADS1115 #2 A0-A3 | CT clamps 5-8 (through burden resistor + bias network) |
| ADS1115 (either) unused channel or dedicated ADC | ZMPT101B analog output (AC voltage reference, in phase with mains) |

## Networking / Protocol

- InfluxDB 2.x on `localhost:8086` (bucket `energy`, token in `.env`).
- Grafana on `http://<pi-ip>:3000`, default admin login changed on first boot (documented in setup).
- Alert checker posts JSON to a configurable webhook URL when any circuit exceeds its threshold for 30+ seconds.

## Setup & Run

```bash
# 1. Install InfluxDB 2.x and Grafana (see their apt repos for arm64)
sudo systemctl enable --now influxdb grafana-server

# 2. Python env
pip3 install -r requirements.txt
cp .env.example .env   # fill in INFLUX_TOKEN, INFLUX_ORG, WEBHOOK_URL

# 3. Start the sampler (writes to InfluxDB continuously)
python3 src/energy_sampler.py

# 4. Start the threshold alert checker
python3 src/alert_checker.py

# 5. Import dashboard/grafana_dashboard.json into Grafana, point it at the "energy" bucket
```

## Known Limitations / Production-Readiness Gaps

- Calibration constants (`CT_RATIO`, `BURDEN_OHMS`) must be tuned per clamp/circuit for accurate readings — ships with reasonable SCT-013-030 defaults only.
- Single shared voltage reference assumes all circuits are on the same phase; split-phase (120/240V US panels) needs two ZMPT101B references and per-leg calculation.
- No power-loss buffering — if InfluxDB is briefly unreachable, samples in that window are dropped rather than queued.

## Extension Ideas

- Add per-appliance disaggregation (NILM) using load-signature clustering on the RMS time series.
- Export monthly cost reports as PDF via a scheduled job reading InfluxDB's Flux query API.
- Integrate with Home Assistant via the InfluxDB integration for automation triggers (e.g., "dryer finished").
