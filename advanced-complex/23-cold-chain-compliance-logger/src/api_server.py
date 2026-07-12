"""
Cold-Chain Compliance Logger — REST API (read/verify/export only).

Never modifies the compliance database — strictly reads, verifies the
hash chain, and exports CSV reports. All endpoints require a bearer token
since this data is compliance-sensitive.
"""
import csv
import io
import sqlite3
from functools import wraps

from flask import Flask, jsonify, request, Response

import config
from hash_chain import verify_chain

app = Flask(__name__)


def require_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("Authorization") != f"Bearer {config.API_TOKEN}":
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/api/v1/units/current")
@require_token
def units_current():
    conn = get_conn()
    result = {}
    for unit_id, info in config.UNITS.items():
        row = conn.execute(
            "SELECT * FROM readings WHERE unit_id=? ORDER BY ts DESC LIMIT 1", (unit_id,)
        ).fetchone()
        if row:
            result[info["name"]] = dict(row)
    conn.close()
    return jsonify(result)


@app.route("/api/v1/units/<unit_id>/history")
@require_token
def unit_history(unit_id):
    hours = request.args.get("hours", "24")
    conn = get_conn()
    rows = conn.execute(
        "SELECT ts, temp_c FROM readings WHERE unit_id=? AND ts >= datetime('now', ?) ORDER BY ts",
        (unit_id, f"-{hours} hours"),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/v1/audit/verify")
@require_token
def audit_verify():
    conn = get_conn()
    rows = conn.execute("SELECT ts, unit_id, temp_c, hash FROM readings ORDER BY id").fetchall()
    conn.close()
    result = verify_chain([(r["ts"], r["unit_id"], r["temp_c"], r["hash"]) for r in rows])
    return jsonify(result)


@app.route("/api/v1/audit/export.csv")
@require_token
def audit_export_csv():
    unit_id = request.args.get("unit_id")
    start = request.args.get("start")
    end = request.args.get("end")

    query = "SELECT ts, unit_id, temp_c, hash FROM readings WHERE 1=1"
    params = []
    if unit_id:
        query += " AND unit_id = ?"
        params.append(unit_id)
    if start:
        query += " AND ts >= ?"
        params.append(start)
    if end:
        query += " AND ts <= ?"
        params.append(end)
    query += " ORDER BY ts"

    conn = get_conn()
    rows = conn.execute(query, params).fetchall()
    conn.close()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["timestamp", "unit_id", "temperature_c", "record_hash"])
    for r in rows:
        writer.writerow([r["ts"], r["unit_id"], r["temp_c"], r["hash"]])

    return Response(buffer.getvalue(), mimetype="text/csv",
                     headers={"Content-Disposition": "attachment; filename=cold_chain_report.csv"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.API_PORT, threaded=True)
