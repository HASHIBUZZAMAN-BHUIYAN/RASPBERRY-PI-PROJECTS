"""
Predictive Maintenance Monitor — anomaly scoring service.

Loads (or trains, on first run / after a retrain request) a scikit-learn
IsolationForest on a healthy-baseline window of feature vectors, scores
each new feature vector from InfluxDB, writes a health score back, and
fires a webhook if a sustained anomaly is detected. Runs independently
of feature_sampler.py — restarting this never interrupts raw sampling.
"""
import os
import time

import joblib
import numpy as np
import requests
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
from sklearn.ensemble import IsolationForest

import config

influx = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)
write_api = influx.write_api(write_options=SYNCHRONOUS)
query_api = influx.query_api()

FEATURE_FIELDS = ["dominant_freq_hz", "rms_vibration", "harmonic_energy_ratio", "current_rms_a", "temperature_c"]
consecutive_anomalies = 0


def fetch_feature_rows(hours: float) -> list:
    flux = f'''
    from(bucket: "{config.INFLUX_BUCKET}")
      |> range(start: -{hours}h)
      |> filter(fn: (r) => r._measurement == "machine_features")
      |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
    '''
    tables = query_api.query(flux, org=config.INFLUX_ORG)
    rows = []
    for table in tables:
        for record in table.records:
            row = [record.values.get(f) for f in FEATURE_FIELDS]
            if all(v is not None for v in row):
                rows.append(row)
    return rows


def train_model(lookback_days: float = config.TRAINING_LOOKBACK_DAYS) -> IsolationForest:
    rows = fetch_feature_rows(lookback_days * 24)
    if len(rows) < 20:
        raise ValueError(f"Not enough historical data to train ({len(rows)} rows) — collect a healthy baseline first.")

    X = np.array(rows)
    model = IsolationForest(n_estimators=200, contamination=0.02, random_state=42)
    model.fit(X)

    os.makedirs(os.path.dirname(config.MODEL_PATH), exist_ok=True)
    joblib.dump(model, config.MODEL_PATH)
    print(f"Model trained on {len(rows)} healthy-baseline rows and saved to {config.MODEL_PATH}")
    return model


def load_or_train_model() -> IsolationForest:
    if os.path.exists(config.MODEL_PATH):
        return joblib.load(config.MODEL_PATH)
    print("No existing model found — training an initial baseline model.")
    return train_model()


def score_to_health(raw_score: float) -> float:
    """IsolationForest's decision_function is roughly in [-0.5, 0.5]; rescale to a 0-100 health score."""
    return float(np.clip((raw_score + 0.5) * 100, 0, 100))


def fire_ticket_webhook(features: dict, health_score: float):
    print(f"MAINTENANCE TICKET: sustained anomaly, health score {health_score:.0f}")
    if config.TICKET_WEBHOOK_URL:
        try:
            requests.post(config.TICKET_WEBHOOK_URL, json={
                "health_score": health_score, "features": features,
            }, timeout=5)
        except requests.RequestException as e:
            print(f"Webhook post failed (non-fatal): {e}")


def get_latest_feature_row() -> dict:
    flux = f'''
    from(bucket: "{config.INFLUX_BUCKET}")
      |> range(start: -5m)
      |> filter(fn: (r) => r._measurement == "machine_features")
      |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
      |> last()
    '''
    tables = query_api.query(flux, org=config.INFLUX_ORG)
    for table in tables:
        for record in table.records:
            return {f: record.values.get(f) for f in FEATURE_FIELDS}
    return {}


def main():
    global consecutive_anomalies
    model = load_or_train_model()

    print("Anomaly monitor running. Ctrl+C to stop.")
    try:
        while True:
            features = get_latest_feature_row()
            if all(v is not None for v in features.values()):
                X = np.array([[features[f] for f in FEATURE_FIELDS]])
                raw_score = model.decision_function(X)[0]
                health_score = score_to_health(raw_score)

                write_api.write(
                    bucket=config.INFLUX_BUCKET,
                    record=Point("health_score").field("value", health_score),
                )
                print(f"Health score: {health_score:.0f}")

                if health_score < config.ANOMALY_SCORE_THRESHOLD:
                    consecutive_anomalies += 1
                    if consecutive_anomalies >= config.MIN_CONSECUTIVE_ANOMALOUS_WINDOWS:
                        fire_ticket_webhook(features, health_score)
                        consecutive_anomalies = 0  # avoid re-firing every cycle
                else:
                    consecutive_anomalies = 0

            time.sleep(config.SAMPLE_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
