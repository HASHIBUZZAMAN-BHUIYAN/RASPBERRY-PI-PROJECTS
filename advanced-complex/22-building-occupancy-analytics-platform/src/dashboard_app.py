"""Flask dashboard — occupancy heatmap and per-zone utilization charts."""
from flask import Flask, jsonify, render_template
from influxdb_client import InfluxDBClient

import config

app = Flask(__name__, template_folder="../dashboard/templates")
influx = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/current")
def api_current():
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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
