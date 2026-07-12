"""Flask dashboard + REST API — health-score trend, feature charts, retrain endpoint."""
from functools import wraps

from flask import Flask, jsonify, request, render_template
from influxdb_client import InfluxDBClient

import config
from anomaly_monitor import train_model

app = Flask(__name__, template_folder="../dashboard/templates")
influx = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)


def require_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("Authorization") != f"Bearer {config.API_TOKEN}":
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/v1/health-score/current")
def health_score_current():
    query_api = influx.query_api()
    flux = f'''
    from(bucket: "{config.INFLUX_BUCKET}")
      |> range(start: -10m)
      |> filter(fn: (r) => r._measurement == "health_score")
      |> last()
    '''
    tables = query_api.query(flux, org=config.INFLUX_ORG)
    for table in tables:
        for record in table.records:
            return jsonify({"health_score": record.get_value(), "ts": record.get_time().isoformat()})
    return jsonify({"health_score": None})


@app.route("/api/v1/health-score/history")
def health_score_history():
    hours = request.args.get("hours", "24")
    query_api = influx.query_api()
    flux = f'''
    from(bucket: "{config.INFLUX_BUCKET}")
      |> range(start: -{hours}h)
      |> filter(fn: (r) => r._measurement == "health_score")
      |> aggregateWindow(every: 15m, fn: mean, createEmpty: false)
    '''
    tables = query_api.query(flux, org=config.INFLUX_ORG)
    series = []
    for table in tables:
        for record in table.records:
            series.append({"ts": record.get_time().isoformat(), "health_score": record.get_value()})
    return jsonify(series)


@app.route("/api/v1/retrain", methods=["POST"])
@require_token
def retrain():
    try:
        train_model()
        return jsonify({"status": "retrained"})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.API_PORT, threaded=True)
