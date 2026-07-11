# Architecture — SDR Spectrum Monitoring Station

## Diagram

```
RTL-SDR dongle ─(IQ samples)─> sampler thread ─> ring buffer of IQ blocks
                                                          │
                                                          v
                                              FFT worker thread (numpy FFT)
                                                          │
                                          ┌───────────────┼───────────────┐
                                          v                               v
                              waterfall buffer (rolling)         detection thread
                              (last N rows of PSD)                (noise floor + threshold)
                                          │                               │
                                          v                               v
                              Flask-SocketIO dashboard          SQLite (detections.db)
                              (base64 PNG waterfall stream)     GPIO activity LED
```

## Component Roles

| Component | Role |
|---|---|
| Sampler thread | Owns the RTL-SDR device handle; continuously reads IQ blocks at the configured sample rate/center frequency (hopping across `SCAN_BANDS` on a timer) |
| FFT worker | Converts each IQ block to a power spectral density row via windowed FFT; appends to the rolling waterfall buffer |
| Detection thread | Maintains an exponential moving average as the noise floor per bin; flags bins exceeding `DETECTION_THRESHOLD_DB` above that floor as an event |
| SQLite (`detections.db`) | Records every detection event: frequency, bandwidth estimate, peak power, timestamp |
| Flask-SocketIO dashboard | Pushes waterfall frames and detection events to the browser over a WebSocket, avoiding HTTP polling overhead for a fast-updating visualization |

## Data Flow

1. The sampler thread reads a block of IQ samples (`SAMPLES_PER_BLOCK`) at the current center frequency.
2. The FFT worker windows the block (Hann window), computes the FFT, converts to dB power, and appends one row to the waterfall ring buffer (fixed number of rows, oldest dropped).
3. The detection thread compares the newest row against a per-bin running noise floor (EMA with a slow time constant so real signals don't pollute the floor estimate); any bin exceeding the floor by `DETECTION_THRESHOLD_DB` for `MIN_CONSECUTIVE_BLOCKS` is logged as an event.
4. Every ~500ms, `sdr_scanner.py` renders the current waterfall buffer to a small PNG on disk (`src/waterfall_latest.png`) and writes the latest spectrum row to `detections.db`'s `spectrum_latest` table.
5. Detection events are inserted into `detections.db` immediately.
6. `dashboard_app.py` (a separate process) polls the PNG file and `detections.db` on a short interval and re-emits both over a Flask-SocketIO WebSocket to connected browsers — it never talks to the RTL-SDR device directly, so restarting the dashboard never interrupts scanning.

## Concurrency Notes

Sampler, FFT, and detection run as three cooperating threads within the `sdr_scanner.py` process, sharing the ring buffer via a `threading.Lock`. The dashboard is a fully separate process/terminal that only reads the PNG snapshot and SQLite database `sdr_scanner.py` produces — decoupling the DSP hot path from any web/WebSocket load.
