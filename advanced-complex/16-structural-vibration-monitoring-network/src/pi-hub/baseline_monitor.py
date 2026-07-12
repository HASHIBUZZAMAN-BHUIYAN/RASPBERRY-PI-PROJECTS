"""
Structural Vibration Monitoring Network — hub baseline-deviation monitor.

Subscribes to per-node spectral feature summaries, maintains a streaming
per-node/per-feature baseline (EMA mean + variance), and flags sustained
deviations as alerts. Logs everything to SQLite for the dashboard.
"""
import json
import sqlite3
from datetime import datetime

import paho.mqtt.client as mqtt

import config

FEATURES = ["dominant_freq_hz", "peak_magnitude", "rms_energy"]
baselines = {}      # node_id -> {feature: {"mean": x, "var": x, "count": n}}
consecutive_deviations = {}  # node_id -> count


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, node_id TEXT NOT NULL,
            dominant_freq_hz REAL, peak_magnitude REAL, rms_energy REAL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, node_id TEXT NOT NULL, feature TEXT NOT NULL,
            value REAL NOT NULL, z_score REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def update_baseline(node_id: str, feature: str, value: float) -> float:
    """Updates the streaming EMA mean/variance and returns the z-score of value."""
    node_baseline = baselines.setdefault(node_id, {})
    stats = node_baseline.setdefault(feature, {"mean": value, "var": 1.0, "count": 0})

    delta = value - stats["mean"]
    stats["mean"] += config.BASELINE_EMA_ALPHA * delta
    stats["var"] = (1 - config.BASELINE_EMA_ALPHA) * (stats["var"] + config.BASELINE_EMA_ALPHA * delta ** 2)
    stats["count"] += 1

    std = max(stats["var"] ** 0.5, 1e-6)
    return delta / std, stats["count"]


def log_reading(node_id: str, feature_vector: dict):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO readings (ts, node_id, dominant_freq_hz, peak_magnitude, rms_energy) VALUES (?,?,?,?,?)",
        (
            datetime.now().isoformat(), node_id,
            feature_vector.get("dominant_freq_hz"), feature_vector.get("peak_magnitude"),
            feature_vector.get("rms_energy"),
        ),
    )
    conn.commit()
    conn.close()


def log_alert(node_id: str, feature: str, value: float, z_score: float):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO alerts (ts, node_id, feature, value, z_score) VALUES (?,?,?,?,?)",
        (datetime.now().isoformat(), node_id, feature, value, z_score),
    )
    conn.commit()
    conn.close()
    print(f"ALERT: {node_id} {feature}={value:.2f} (z={z_score:.1f})")


def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker (rc={rc})")
    client.subscribe("vibration/+/spectrum")


def on_message(client, userdata, msg):
    node_id = msg.topic.split("/")[1]
    try:
        feature_vector = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        return

    log_reading(node_id, feature_vector)

    deviated = False
    for feature in FEATURES:
        value = feature_vector.get(feature)
        if value is None:
            continue
        z_score, count = update_baseline(node_id, feature, value)
        if count < config.MIN_READINGS_BEFORE_ALERTING:
            continue
        if abs(z_score) > config.DEVIATION_SIGMA:
            deviated = True
            consecutive_deviations[node_id] = consecutive_deviations.get(node_id, 0) + 1
            if consecutive_deviations[node_id] >= config.MIN_CONSECUTIVE_READINGS:
                log_alert(node_id, feature, value, z_score)

    if not deviated:
        consecutive_deviations[node_id] = 0


def main():
    init_db()
    client = mqtt.Client()
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=30)

    print("Baseline monitor running. Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
