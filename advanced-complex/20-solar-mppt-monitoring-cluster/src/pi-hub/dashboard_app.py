"""Flask dashboard — live and historical per-string/total solar output."""
from flask import Flask, jsonify, request, render_template
from influxdb_client import InfluxDBClient

import config

app = Flask(__name__, template_folder="../../dashboard/templates")
influx = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/latest")
def api_latest():
    query_api = influx.query_api()
    flux = f'''
    from(bucket: "{config.INFLUX_BUCKET}")
      |> range(start: -5m)
      |> filter(fn: (r) => r._measurement == "solar_power" and r._field == "watts")
      |> group(columns: ["string_id"])
      |> last()
    '''
    tables = query_api.query(flux, org=config.INFLUX_ORG)
    result = {}
    for table in tables:
        for record in table.records:
            result[record.values.get("string_id")] = record.get_value()
    return jsonify(result)


@app.route("/api/history")
def api_history():
    hours = request.args.get("hours", "24")
    query_api = influx.query_api()
    flux = f'''
    from(bucket: "{config.INFLUX_BUCKET}")
      |> range(start: -{hours}h)
      |> filter(fn: (r) => r._measurement == "solar_power" and r._field == "watts")
      |> aggregateWindow(every: 10m, fn: mean, createEmpty: false)
      |> group(columns: ["string_id"])
    '''
    tables = query_api.query(flux, org=config.INFLUX_ORG)
    series = {}
    for table in tables:
        for record in table.records:
            string_id = record.values.get("string_id")
            series.setdefault(string_id, []).append(
                {"ts": record.get_time().isoformat(), "watts": record.get_value()}
            )
    return jsonify(series)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
