"""Flask dashboard — live readings, history graphs, and alerts."""
import sqlite3

from flask import Flask, jsonify, request, render_template

import config

app = Flask(__name__, template_folder="../dashboard/templates")


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/latest")
def api_latest():
    conn = get_conn()
    metrics = [r["metric"] for r in conn.execute("SELECT DISTINCT metric FROM readings")]
    latest = {}
    for metric in metrics:
        row = conn.execute(
            "SELECT value, ts FROM readings WHERE metric=? ORDER BY ts DESC LIMIT 1", (metric,)
        ).fetchone()
        if row:
            latest[metric] = {"value": row["value"], "ts": row["ts"]}
    conn.close()
    return jsonify(latest)


@app.route("/api/history")
def api_history():
    metric = request.args.get("metric")
    hours = float(request.args.get("hours", 24))
    conn = get_conn()
    rows = conn.execute(
        "SELECT ts, value FROM readings WHERE metric=? AND ts >= datetime('now', ?) ORDER BY ts",
        (metric, f"-{hours} hours"),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/alerts")
def api_alerts():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM alerts ORDER BY ts DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, threaded=True)
