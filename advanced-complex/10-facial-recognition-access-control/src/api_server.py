"""
Facial-Recognition Access Control — REST API (separate process).

Reads the encrypted access log for review and allows authenticated remote
enrollment/removal of users. Never touches the door relay directly.
"""
import os
import sqlite3
import tempfile
from functools import wraps

from flask import Flask, jsonify, request

import config
from db import get_access_log_conn
from enroll_face import enroll, init_users_db

app = Flask(__name__)


def require_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if auth != f"Bearer {config.API_TOKEN}":
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/api/events")
@require_token
def api_events():
    hours = float(request.args.get("hours", 24))
    conn = get_access_log_conn()
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM events WHERE ts >= datetime('now', ?) ORDER BY ts DESC",
        (f"-{hours} hours",),
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/enroll", methods=["POST"])
@require_token
def api_enroll():
    name = request.form.get("name")
    image_file = request.files.get("image")
    if not name or not image_file:
        return jsonify({"error": "name and image are required"}), 400

    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        image_file.save(tmp.name)
        success = enroll(name, tmp.name)
    os.unlink(tmp.name)

    if not success:
        return jsonify({"error": "no face detected in image"}), 400
    return jsonify({"status": "enrolled", "name": name})


@app.route("/api/users/<name>", methods=["DELETE"])
@require_token
def api_delete_user(name):
    conn = init_users_db()
    conn.execute("DELETE FROM users WHERE name=?", (name,))
    conn.commit()
    conn.close()
    return jsonify({"status": "deleted", "name": name})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.API_PORT, threaded=True)
