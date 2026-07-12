"""
Solar MPPT Monitoring Cluster — hub aggregator.

Subscribes to per-string telemetry from ESP32 monitor nodes, writes power
readings to InfluxDB, and flags strings whose output is significantly
below their own time-of-day baseline (while accounting for whole-fleet
dips likely caused by weather rather than a string-specific fault).
"""
import json
from datetime import datetime

import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

import config

influx = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)
write_api = influx.write_api(write_options=SYNCHRONOUS)

# string_id -> {hour: baseline_watts}
hourly_baselines = {}
latest_power = {}   # string_id -> last computed watts, for fleet-relative comparison


def update_baseline(string_id: str, hour: int, watts: float) -> float:
    baselines = hourly_baselines.setdefault(string_id, {})
    prev = baselines.get(hour, watts)
    baselines[hour] = (1 - config.BASELINE_EMA_ALPHA) * prev + config.BASELINE_EMA_ALPHA * watts
    return baselines[hour]


def fleet_relative_drop() -> float:
    """Average ratio of current power to baseline across all known strings, as a fleet-wide signal."""
    ratios = []
    now_hour = datetime.now().hour
    for string_id, watts in latest_power.items():
        baseline = hourly_baselines.get(string_id, {}).get(now_hour)
        if baseline and baseline > 0:
            ratios.append(watts / baseline)
    return sum(ratios) / len(ratios) if ratios else 1.0


def check_string_efficiency(string_id: str, watts: float, baseline: float):
    if baseline <= 0:
        return
    string_ratio = watts / baseline
    fleet_ratio = fleet_relative_drop()

    # Only flag if this string dropped much more than the fleet average (isolates a local fault)
    if string_ratio < config.LOW_EFFICIENCY_RATIO and (fleet_ratio - string_ratio) > config.FLEET_DIP_TOLERANCE:
        print(f"ALERT: string '{string_id}' underperforming — {watts:.1f}W vs baseline {baseline:.1f}W "
              f"(fleet average ratio {fleet_ratio:.2f}, this string {string_ratio:.2f})")


def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker (rc={rc})")
    client.subscribe("solar/+/telemetry")


def on_message(client, userdata, msg):
    string_id = msg.topic.split("/")[1]
    try:
        payload = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        return

    voltage = payload.get("voltage_v")
    current = payload.get("current_a")
    if voltage is None or current is None:
        return

    watts = voltage * current
    latest_power[string_id] = watts
    hour = datetime.now().hour
    baseline = update_baseline(string_id, hour, watts)

    write_api.write(
        bucket=config.INFLUX_BUCKET,
        record=Point("solar_power").tag("string_id", string_id)
        .field("watts", watts).field("voltage_v", voltage).field("current_a", current),
    )

    check_string_efficiency(string_id, watts, baseline)
    print(f"[{string_id}] {watts:.1f}W ({voltage:.1f}V x {current:.2f}A)")


def main():
    client = mqtt.Client()
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=30)

    print("Solar aggregator running. Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
