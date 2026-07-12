# Aquaponics Closed-Loop Water Quality Controller

A production-grade single-Pi controller for an aquaponics/hydroponics system: pH, dissolved oxygen, water temperature, and TDS (total dissolved solids) sensors feed closed-loop dosing-pump and aerator control to keep water chemistry within safe bounds for both fish and plants, with historical analytics and alerting for excursions that need a human's attention.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board flagship)
**Board:** Raspberry Pi 4B+ — analog sensor polling plus closed-loop dosing-pump control is not compute-heavy; a 4B+ is the right fit, freeing budget for a Pi 5 elsewhere in a multi-system homestead setup.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| Analog pH sensor (via ADS1115 ADC) | 1 |
| Analog dissolved-oxygen (DO) sensor (via ADS1115 ADC) | 1 |
| DS18B20 waterproof temperature probe | 1 |
| Analog TDS/EC sensor (via ADS1115 ADC) | 1 |
| Peristaltic dosing pumps (pH-up, pH-down solutions) | 2 |
| Air pump / aerator relay | 1 |
| Status/alert LED + buzzer | 1 each |

## Architecture

See [architecture.md](architecture.md). Data flow: all four water-quality sensors are polled on a fixed cycle (three via the shared ADS1115 ADC, one via 1-Wire); a closed-loop dosing controller compares pH against a safe band and triggers short, rate-limited pulses of the appropriate dosing pump (pH-up or pH-down) with a mandatory settling/cooldown period between doses to avoid over-correction (a classic risk in chemical dosing loops); dissolved oxygen below a safe threshold triggers the aerator relay; every reading and every dosing/aeration action is logged to SQLite; a Flask dashboard shows live readings, historical trend charts, and a dosing-event log; a webhook alert fires if pH or DO drift outside safe bounds despite active correction (signaling a problem beyond what automated dosing can fix — e.g. a much larger chemistry shift than the dosing pumps are sized for).

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO2 (SDA) / GPIO3 (SCL) | 3 / 5 | ADS1115 (pH, DO, TDS channels) |
| GPIO4 | 7 | DS18B20 water temperature (1-Wire, 4.7kΩ pull-up) |
| GPIO17 | 11 | pH-up dosing pump relay |
| GPIO27 | 13 | pH-down dosing pump relay |
| GPIO22 | 15 | Aerator relay |
| GPIO23 | 16 | Alert LED |
| GPIO24 | 18 | Alert buzzer |

## Networking / Protocol

- Flask dashboard + REST API on `http://<pi-ip>:5000`.
- `GET /api/v1/water-quality/current` and `/history?hours=` — sensor readings.
- `GET /api/v1/dosing-log` — every dosing/aeration action with reasoning.
- Webhook POST on a sustained out-of-bounds condition (`.env` holds `ALERT_WEBHOOK_URL`).

## Setup & Deployment

```bash
sudo raspi-config nonint do_i2c 0
sudo raspi-config nonint do_onewire 0
pip3 install -r requirements.txt
cp .env.example .env   # set safe pH/DO/temp bounds, ALERT_WEBHOOK_URL

python3 src/water_quality_controller.py   # sensor polling + closed-loop dosing/aeration + logging
python3 src/dashboard_app.py              # dashboard + REST API, separate terminal
```

Calibrate the pH and DO analog sensors against known reference solutions before first use — see comments in `src/config.py` for the calibration constants this project assumes.

## Known Limitations / What Would Be Needed for Production

- Dosing-pump rate-limiting and cooldown periods are conservative defaults, not tuned to a specific system's water volume — under-sized cooldowns on a small tank could still cause dosing overshoot; tune `DOSE_COOLDOWN_SECONDS` and `DOSE_PULSE_SECONDS` per your actual volume.
- A single Pi is a single point of failure for fish-safety-critical dosing — a production system should add a hardware failsafe (e.g. a mechanical pH-drift alarm float switch) independent of the software loop.
- No nutrient/ammonia sensing in this build — a full aquaponics system would also want ammonia/nitrite monitoring, which typically requires more expensive probes or periodic manual test-strip logging.

## Extension Ideas

- Add ammonia/nitrite sensing (or a manual test-strip logging UI) for full aquaponics nitrogen-cycle monitoring.
- Add a water-level sensor with float-switch-triggered top-off pump for evaporation compensation.
- Integrate with the greenhouse controller project (05) for a combined climate + water-chemistry dashboard in a hybrid greenhouse/aquaponics setup.
