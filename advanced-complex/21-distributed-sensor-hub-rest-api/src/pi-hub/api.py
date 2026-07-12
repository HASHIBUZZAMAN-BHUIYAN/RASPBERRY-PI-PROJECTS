"""
Distributed Sensor Hub — FastAPI REST API with bearer-token auth.

Single ingestion endpoint for both the ESP32 node (posts directly over
Wi-Fi) and the Arduino node (relayed through serial_bridge.py) — a node's
identity comes from its validated bearer token, never from a client-
supplied field, so one node's token cannot be used to spoof another.
"""
import sqlite3
import threading
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel

import config

app = FastAPI(title="Distributed Sensor Hub API", version="1.0")
db_lock = threading.Lock()


class ReadingIn(BaseModel):
    node_id: str
    sensor_type: str
    value: float
    unit: str


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, node_id TEXT NOT NULL,
            sensor_type TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


init_db()


def authenticate(authorization: Optional[str]) -> str:
    """Validates the bearer token and returns the canonical node_id it belongs to."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing or malformed Authorization header")

    token = authorization.removeprefix("Bearer ").strip()
    node_id = config.NODE_TOKENS.get(token)
    if not node_id:
        raise HTTPException(status_code=401, detail="invalid token")
    return node_id


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/v1/readings")
def post_reading(reading: ReadingIn, authorization: Optional[str] = Header(None)):
    authenticated_node_id = authenticate(authorization)

    # Cross-check: the body's node_id must match the token's owner, preventing
    # a node from injecting readings under a different node's identity.
    if reading.node_id != authenticated_node_id:
        raise HTTPException(
            status_code=403,
            detail=f"token does not authorize node_id '{reading.node_id}'",
        )

    with db_lock:
        conn = sqlite3.connect(config.DB_PATH)
        conn.execute(
            "INSERT INTO readings (ts, node_id, sensor_type, value, unit) VALUES (?,?,?,?,?)",
            (datetime.now().isoformat(), reading.node_id, reading.sensor_type, reading.value, reading.unit),
        )
        conn.commit()
        conn.close()

    return {"status": "stored", "node_id": reading.node_id}


@app.get("/api/v1/readings")
def get_readings(
    node_id: Optional[str] = None,
    since_hours: float = Query(24.0),
    limit: int = Query(100, le=1000),
    authorization: Optional[str] = Header(None),
):
    authenticate(authorization)  # any valid node/dashboard token may read

    query = "SELECT * FROM readings WHERE ts >= datetime('now', ?)"
    params: list = [f"-{since_hours} hours"]
    if node_id:
        query += " AND node_id = ?"
        params.append(node_id)
    query += " ORDER BY ts DESC LIMIT ?"
    params.append(limit)

    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/v1/analytics/summary")
def get_analytics_summary(
    node_id: Optional[str] = None,
    hours: float = Query(24.0),
    authorization: Optional[str] = Header(None),
):
    authenticate(authorization)

    query = """
        SELECT node_id, sensor_type,
               MIN(value) as min_value, MAX(value) as max_value,
               AVG(value) as avg_value, COUNT(*) as reading_count
        FROM readings
        WHERE ts >= datetime('now', ?)
    """
    params: list = [f"-{hours} hours"]
    if node_id:
        query += " AND node_id = ?"
        params.append(node_id)
    query += " GROUP BY node_id, sensor_type"

    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]
