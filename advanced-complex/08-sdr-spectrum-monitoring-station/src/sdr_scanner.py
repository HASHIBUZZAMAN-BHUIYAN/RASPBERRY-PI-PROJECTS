"""
SDR Spectrum Monitoring Station — sampler + FFT + detection engine.

Owns the RTL-SDR device. Hops across configured bands, computes a rolling
waterfall, detects signals above a running noise floor, and writes a PNG
snapshot + SQLite events for dashboard_app.py (a separate process) to serve.
"""
import sqlite3
import threading
import time
from datetime import datetime

import numpy as np
from PIL import Image
from rtlsdr import RtlSdr

import config

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

waterfall = np.zeros((config.WATERFALL_ROWS, config.SAMPLES_PER_BLOCK))
waterfall_lock = threading.Lock()
noise_floor = None
consecutive_hits = None
band_index = 0


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS detections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, center_freq_hz INTEGER, bin_freq_hz REAL,
            peak_power_db REAL
        )
    """)
    conn.commit()
    conn.close()


def compute_psd_db(iq_samples: np.ndarray) -> np.ndarray:
    windowed = iq_samples * np.hanning(len(iq_samples))
    spectrum = np.fft.fftshift(np.fft.fft(windowed))
    power = np.abs(spectrum) ** 2
    return 10 * np.log10(power + 1e-12)


def render_waterfall_png():
    with waterfall_lock:
        normalized = np.clip((waterfall + 100) * 2.5, 0, 255).astype(np.uint8)
    img = Image.fromarray(normalized, mode="L").convert("RGB")
    img.save(config.WATERFALL_PNG_PATH)


def detect_signals(psd_db: np.ndarray, center_freq_hz: int, sample_rate_hz: int):
    global noise_floor, consecutive_hits
    if noise_floor is None:
        noise_floor = psd_db.copy()
        consecutive_hits = np.zeros(len(psd_db), dtype=int)
        return

    noise_floor[:] = (
        (1 - config.NOISE_FLOOR_EMA_ALPHA) * noise_floor
        + config.NOISE_FLOOR_EMA_ALPHA * psd_db
    )

    above = psd_db > (noise_floor + config.DETECTION_THRESHOLD_DB)
    consecutive_hits[above] += 1
    consecutive_hits[~above] = 0

    hit_bins = np.where(consecutive_hits >= config.MIN_CONSECUTIVE_BLOCKS)[0]
    if len(hit_bins) == 0:
        return

    freqs = np.fft.fftshift(np.fft.fftfreq(len(psd_db), d=1 / sample_rate_hz)) + center_freq_hz
    conn = sqlite3.connect(config.DB_PATH)
    for idx in hit_bins:
        conn.execute(
            "INSERT INTO detections (ts, center_freq_hz, bin_freq_hz, peak_power_db) VALUES (?,?,?,?)",
            (datetime.now().isoformat(), center_freq_hz, float(freqs[idx]), float(psd_db[idx])),
        )
    conn.commit()
    conn.close()

    if GPIO_AVAILABLE:
        GPIO.output(config.ACTIVITY_LED_PIN, GPIO.HIGH)
        threading.Timer(0.5, lambda: GPIO.output(config.ACTIVITY_LED_PIN, GPIO.LOW)).start()

    consecutive_hits[hit_bins] = 0  # avoid re-logging the same continuous carrier every block


def scanner_loop(sdr: RtlSdr):
    global band_index
    band_switch_time = time.time()

    while True:
        center_freq, span = config.SCAN_BANDS[band_index]
        sdr.center_freq = center_freq
        sdr.sample_rate = config.SAMPLE_RATE_HZ

        samples = sdr.read_samples(config.SAMPLES_PER_BLOCK)
        psd_db = compute_psd_db(samples)

        with waterfall_lock:
            waterfall[:-1] = waterfall[1:]
            waterfall[-1] = psd_db

        detect_signals(psd_db, center_freq, config.SAMPLE_RATE_HZ)
        render_waterfall_png()

        if time.time() - band_switch_time > config.SECONDS_PER_BAND:
            band_index = (band_index + 1) % len(config.SCAN_BANDS)
            band_switch_time = time.time()


def main():
    init_db()
    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(config.ACTIVITY_LED_PIN, GPIO.OUT, initial=GPIO.LOW)

    sdr = RtlSdr()
    print("SDR scanner running. Ctrl+C to stop.")
    try:
        scanner_loop(sdr)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        sdr.close()
        if GPIO_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
