"""
Predictive Maintenance Monitor — feature sampler.

Samples the accelerometer, current sensor, and temperature probe over
rolling windows, extracts an ML-ready feature vector, and writes it to
InfluxDB. Runs continuously and independently of the anomaly scorer.
"""
import time

import numpy as np
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

import config

try:
    import board
    import busio
    import adafruit_adxl34x
    import adafruit_ads1x15.ads1115 as ADS
    from adafruit_ads1x15.analog_in import AnalogIn
    from w1thermsensor import W1ThermSensor
    HARDWARE_AVAILABLE = True
except (ImportError, NotImplementedError):
    HARDWARE_AVAILABLE = False

influx = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)
write_api = influx.write_api(write_options=SYNCHRONOUS)


def sample_vibration_window(accel) -> np.ndarray:
    n_samples = int(config.ACCEL_SAMPLE_RATE_HZ * config.SAMPLE_WINDOW_SECONDS)
    dt = 1.0 / config.ACCEL_SAMPLE_RATE_HZ
    magnitudes = np.zeros(n_samples)
    for i in range(n_samples):
        if HARDWARE_AVAILABLE:
            x, y, z = accel.acceleration
        else:
            x, y, z = np.random.normal(0, 0.05, 3)
        magnitudes[i] = (x ** 2 + y ** 2 + z ** 2) ** 0.5
        time.sleep(dt)
    return magnitudes


def extract_vibration_features(samples: np.ndarray) -> dict:
    windowed = samples - np.mean(samples)
    fft = np.fft.rfft(windowed * np.hanning(len(windowed)))
    freqs = np.fft.rfftfreq(len(windowed), d=1.0 / config.ACCEL_SAMPLE_RATE_HZ)
    magnitude_spectrum = np.abs(fft)

    dominant_idx = int(np.argmax(magnitude_spectrum[1:])) + 1
    fundamental = magnitude_spectrum[dominant_idx]
    harmonic_idx = min(dominant_idx * 2, len(magnitude_spectrum) - 1)
    harmonic_ratio = magnitude_spectrum[harmonic_idx] / fundamental if fundamental > 0 else 0.0

    return {
        "dominant_freq_hz": float(freqs[dominant_idx]),
        "rms_vibration": float(np.sqrt(np.mean(samples ** 2))),
        "harmonic_energy_ratio": float(harmonic_ratio),
    }


def read_current_rms(channel) -> float:
    n_samples = 60
    sum_sq = 0.0
    for _ in range(n_samples):
        volts = channel.voltage - 1.65
        amps = volts * config.CT_RATIO / (config.BURDEN_OHMS / 1000.0) / 1000.0
        sum_sq += amps * amps
        time.sleep(1 / (60 * n_samples))
    return (sum_sq / n_samples) ** 0.5


def main():
    if HARDWARE_AVAILABLE:
        i2c = busio.I2C(board.SCL, board.SDA)
        accel = adafruit_adxl34x.ADXL345(i2c)
        ads = ADS.ADS1115(i2c)
        current_channel = AnalogIn(ads, ADS.P0)
        temp_sensor = W1ThermSensor()
    else:
        accel = current_channel = temp_sensor = None
        print("Hardware libraries unavailable — running with simulated data.")

    print("Feature sampler running. Ctrl+C to stop.")
    try:
        while True:
            samples = sample_vibration_window(accel)
            features = extract_vibration_features(samples)
            features["current_rms_a"] = read_current_rms(current_channel) if HARDWARE_AVAILABLE else 2.0
            features["temperature_c"] = temp_sensor.get_temperature() if HARDWARE_AVAILABLE else 45.0

            point = Point("machine_features")
            for key, value in features.items():
                point = point.field(key, value)
            write_api.write(bucket=config.INFLUX_BUCKET, record=point)

            print(f"Features: {features}")
            time.sleep(config.SAMPLE_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
