"""Building Occupancy Analytics Platform — REST API (reads InfluxDB directly)."""
from functools import wraps

from flask import Flask, jsonify, request
from influxdb_client import InfluxDBClient

import config

app = Flask(__name__)
influx = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)


def require_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("Authorization") != f"Bearer {config.API_TOKEN}":
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/api/v1/occupancy/current")
def current_occupancy():
    query_api = influx.query_api()
    flux = f'''
    from(bucket: "{config.INFLUX_BUCKET}")
      |> range(start: -2m)
      |> filter(fn: (r) => r._measurement == "occupancy" and r._field == "person_count")
      |> group(columns: ["zone"])
      |> last()
    '''
    tables = query_api.query(flux, org=config.INFLUX_ORG)
    result = {}
    for table in tables:
        for record in table.records:
            result[record.values.get("zone")] = record.get_value()
    return jsonify(result)


@app.route("/api/v1/occupancy/history")
def occupancy_history():
    zone = request.args.get("zone")
    hours = request.args.get("hours", "24")
    zone_filter = f'|> filter(fn: (r) => r.zone == "{zone}")' if zone else ""
    query_api = influx.query_api()
    flux = f'''
    from(bucket: "{config.INFLUX_BUCKET}")
      |> range(start: -{hours}h)
      |> filter(fn: (r) => r._measurement == "occupancy" and r._field == "person_count")
      {zone_filter}
      |> aggregateWindow(every: 15m, fn: mean, createEmpty: false)
    '''
    tables = query_api.query(flux, org=config.INFLUX_ORG)
    series = []
    for table in tables:
        for record in table.records:
            series.append({
                "zone": record.values.get("zone"),
                "ts": record.get_time().isoformat(),
                "person_count": record.get_value(),
            })
    return jsonify(series)


@app.route("/api/v1/occupancy/ingest", methods=["POST"])
@require_token
def ingest():
    # Placeholder for any external system that wants to push occupancy data
    # directly rather than via the InfluxDB write path the workers use.
    return jsonify({"status": "not_needed_workers_write_directly"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.API_PORT, threaded=True)
