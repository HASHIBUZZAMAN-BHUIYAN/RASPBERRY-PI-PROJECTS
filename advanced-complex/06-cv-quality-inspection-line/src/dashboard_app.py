"""Flask dashboard — yield rate, defect-type breakdown, reject image review."""
import sqlite3

from flask import Flask, jsonify, send_from_directory, render_template

import config

app = Flask(__name__, template_folder="../dashboard/templates")


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/stats")
def api_stats():
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) c FROM inspections").fetchone()["c"]
    passed = conn.execute("SELECT COUNT(*) c FROM inspections WHERE action='pass'").fetchone()["c"]
    by_label = conn.execute(
        "SELECT label, COUNT(*) c FROM inspections WHERE action='reject' GROUP BY label ORDER BY c DESC"
    ).fetchall()
    conn.close()
    yield_rate = round((passed / total) * 100, 1) if total else 100.0
    return jsonify({
        "total_inspected": total,
        "yield_rate_pct": yield_rate,
        "defect_breakdown": [dict(r) for r in by_label],
    })


@app.route("/api/rejects")
def api_rejects():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM inspections WHERE action='reject' ORDER BY ts DESC LIMIT 30"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/rejects/<path:filename>")
def serve_reject_image(filename):
    return send_from_directory(config.REJECTS_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
