"""
Energy Monitor — threshold alert checker.

Independently polls InfluxDB every 30s for circuits whose rolling average
power exceeds ALERT_THRESHOLD_WATTS, and posts a webhook when they do.
Decoupled from the sampler so alerting logic can evolve independently.
"""
import os
import time

import requests
from influxdb_client import InfluxDBClient
from dotenv import load_dotenv

load_dotenv()

INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN")
INFLUX_ORG = os.getenv("INFLUX_ORG", "home")
BUCKET = os.getenv("INFLUX_BUCKET", "energy")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
THRESHOLD_W = float(os.getenv("ALERT_THRESHOLD_WATTS", "3500"))
POLL_SECONDS = 30

FLUX_QUERY = f'''
from(bucket: "{BUCKET}")
  |> range(start: -{POLL_SECONDS}s)
  |> filter(fn: (r) => r._measurement == "power_w" and r._field == "watts")
  |> group(columns: ["circuit"])
  |> mean()
'''

already_alerting = set()


def check_once(client: InfluxDBClient):
    query_api = client.query_api()
    tables = query_api.query(FLUX_QUERY, org=INFLUX_ORG)
    for table in tables:
        for record in table.records:
            circuit = record.values.get("circuit")
            avg_watts = record.get_value()
            if avg_watts is None:
                continue
            if avg_watts > THRESHOLD_W and circuit not in already_alerting:
                fire_alert(circuit, avg_watts)
                already_alerting.add(circuit)
            elif avg_watts <= THRESHOLD_W and circuit in already_alerting:
                already_alerting.discard(circuit)


def fire_alert(circuit: str, watts: float):
    payload = {"circuit": circuit, "watts": round(watts, 1), "threshold": THRESHOLD_W}
    print(f"ALERT: {circuit} drawing {watts:.0f}W (threshold {THRESHOLD_W}W)")
    if WEBHOOK_URL:
        try:
            requests.post(WEBHOOK_URL, json=payload, timeout=5)
        except requests.RequestException as e:
            print(f"Webhook post failed: {e}")


def main():
    client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
    print(f"Alert checker running (threshold {THRESHOLD_W}W). Ctrl+C to stop.")
    try:
        while True:
            check_once(client)
            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
