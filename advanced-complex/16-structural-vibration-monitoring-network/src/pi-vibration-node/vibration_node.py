"""
Structural Vibration Monitoring Network — vibration node.

Deploy this identical script on each node with a different .env
(NODE_ID/credentials/mount location). Samples an ADXL345 accelerometer,
computes an FFT locally, and publishes a compact feature vector (not the
raw waveform) to the hub over MQTT.
"""
import json
import os
import time

import numpy as np
import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

HUB_MQTT_HOST = os.getenv("HUB_MQTT_HOST", "localhost")
HUB_MQTT_PORT = int(os.getenv("HUB_MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "vibration_node_1")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")
NODE_ID = os.getenv("NODE_ID", "vibration_node_1")

SAMPLE_RATE_HZ = 200
WINDOW_SECONDS = 1.5
PUBLISH_INTERVAL_SECONDS = 3

try:
    import board
    import busio
    import adafruit_adxl34x
    HARDWARE_AVAILABLE = True
except (ImportError, NotImplementedError):
    HARDWARE_AVAILABLE = False


def sample_window(accel) -> np.ndarray:
    n_samples = int(SAMPLE_RATE_HZ * WINDOW_SECONDS)
    dt = 1.0 / SAMPLE_RATE_HZ
    magnitudes = np.zeros(n_samples)
    for i in range(n_samples):
        if HARDWARE_AVAILABLE:
            x, y, z = accel.acceleration
        else:
            x, y, z = np.random.normal(0, 0.05, 3)  # simulated idle vibration for dev/demo
        magnitudes[i] = (x ** 2 + y ** 2 + z ** 2) ** 0.5
        time.sleep(dt)
    return magnitudes


def extract_features(samples: np.ndarray) -> dict:
    windowed = samples - np.mean(samples)
    fft = np.fft.rfft(windowed * np.hanning(len(windowed)))
    freqs = np.fft.rfftfreq(len(windowed), d=1.0 / SAMPLE_RATE_HZ)
    magnitude_spectrum = np.abs(fft)

    dominant_idx = int(np.argmax(magnitude_spectrum[1:])) + 1  # skip DC bin
    return {
        "dominant_freq_hz": float(freqs[dominant_idx]),
        "peak_magnitude": float(magnitude_spectrum[dominant_idx]),
        "rms_energy": float(np.sqrt(np.mean(samples ** 2))),
    }


def main():
    if HARDWARE_AVAILABLE:
        i2c = busio.I2C(board.SCL, board.SDA)
        accel = adafruit_adxl34x.ADXL345(i2c)
    else:
        accel = None
        print("Accelerometer library unavailable — running with simulated data.")

    client = mqtt.Client(client_id=NODE_ID)
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.connect(HUB_MQTT_HOST, HUB_MQTT_PORT, keepalive=30)
    client.loop_start()

    print(f"Vibration node '{NODE_ID}' running. Ctrl+C to stop.")
    try:
        while True:
            samples = sample_window(accel)
            features = extract_features(samples)
            client.publish(f"vibration/{NODE_ID}/spectrum", json.dumps(features))
            print(f"[{NODE_ID}] {features}")
            time.sleep(max(0, PUBLISH_INTERVAL_SECONDS - WINDOW_SECONDS))
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        client.loop_stop()


if __name__ == "__main__":
    main()
