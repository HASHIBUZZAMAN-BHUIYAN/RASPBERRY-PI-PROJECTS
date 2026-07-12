"""Flask dashboard — security findings and escalations timeline."""
import sqlite3

from flask import Flask, jsonify, request, render_template

import config

app = Flask(__name__, template_folder="../../dashboard/templates")


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/findings")
def api_findings():
    segment = request.args.get("segment")
    conn = get_conn()
    if segment:
        rows = conn.execute(
            "SELECT * FROM findings WHERE segment=? ORDER BY ts DESC LIMIT 100", (segment,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM findings ORDER BY ts DESC LIMIT 100").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


if __name__ == "__main__":
    # For a self-signed dev cert: app.run(..., ssl_context=('cert.pem', 'key.pem'))
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)
