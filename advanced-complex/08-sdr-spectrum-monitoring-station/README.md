# SDR Spectrum Monitoring Station

A software-defined-radio spectrum watcher: an RTL-SDR dongle continuously scans a configured frequency range, a real-time FFT pipeline builds a rolling waterfall, a signal-detection thread flags new/unusual activity above the noise floor, and a live web dashboard renders the waterfall plus a logged history of detected signal events.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 5 — continuous FFT processing of IQ samples at a useful sample rate is real DSP work; the Pi 5's CPU keeps the waterfall smooth where a 4B+ would start dropping frames at wider spans.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 | 1 |
| RTL-SDR USB dongle (RTL2832U-based) | 1 |
| Wideband antenna (appropriate for target frequency range) | 1 |
| Status LED (activity indicator) | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: a sampler thread pulls IQ blocks from the RTL-SDR at a fixed sample rate; an FFT worker thread computes power spectral density per block and pushes rows into a rolling waterfall buffer; a signal-detection thread compares each new spectrum against a rolling noise-floor estimate and logs any bin exceeding threshold as a detection event in SQLite; a Flask + WebSocket dashboard streams the live waterfall image and detection event feed to the browser.

## Wiring / Connection Guide

N/A — software-defined radio, no GPIO wiring required beyond USB. Optional: status LED on GPIO17 driven by the signal-detection thread when an event is active.

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| USB 3.0 | — | RTL-SDR dongle |
| GPIO17 (optional) | 11 | Activity status LED (+330 Ω to GND) |

## Networking / Protocol

- Flask + Flask-SocketIO dashboard on `http://<pi-ip>:5000`.
- WebSocket channel `waterfall_update` streams base64 PNG waterfall frames (~2 fps) to connected browsers.
- `GET /api/detections` — recent signal-detection events (frequency, bandwidth, timestamp, peak power).

## Setup & Run

```bash
sudo apt install -y rtl-sdr librtlsdr-dev
pip3 install -r requirements.txt

python3 src/sdr_scanner.py     # sampler + FFT + detection engine
python3 src/dashboard_app.py   # WebSocket dashboard, separate terminal
```

## Known Limitations / Production-Readiness Gaps

- RTL-SDR dongles have a limited instantaneous bandwidth (~2.4MHz) — scanning a wide range means hopping across sub-bands, trading time resolution for coverage (see `SCAN_BANDS` in `config.py`).
- Signal classification is purely threshold/energy-based; it flags "something is here" but not *what* — pairing with a demodulator (e.g. for known ham/ISM bands) is a manual follow-up.
- No persistent long-term IQ recording (storage-prohibitive at scale) — only detection events and downsampled spectra are retained.

## Extension Ideas

- Add automatic modulation classification (AM/FM/digital) via a lightweight ML classifier on spectral features.
- Cross-reference detected frequencies against a public band-plan database to auto-label likely services.
- Trigger IQ recording snippets (a few seconds) specifically around detected events for later offline analysis.
