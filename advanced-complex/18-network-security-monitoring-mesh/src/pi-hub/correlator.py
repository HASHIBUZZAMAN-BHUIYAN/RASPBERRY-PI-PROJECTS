"""
Network Security Monitoring Mesh — hub correlator (MQTT over TLS).

Subscribes to per-segment findings from tap nodes and escalates when the
same source IP appears across multiple segments within a short window,
suggesting lateral movement rather than a one-off local anomaly.
"""
import json
import sqlite3
from collections import defaultdict
from datetime import datetime

import paho.mqtt.client as mqtt

import config

recent_findings_by_source = defaultdict(list)  # source_ip -> [(segment, timestamp)]


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS findings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, segment TEXT NOT NULL, source_ip TEXT,
            kind TEXT NOT NULL, detail TEXT, escalated INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


def log_finding(segment, source_ip, kind, detail, escalated=False):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO findings (ts, segment, source_ip, kind, detail, escalated) VALUES (?,?,?,?,?,?)",
        (datetime.now().isoformat(), segment, source_ip, kind, detail, int(escalated)),
    )
    conn.commit()
    conn.close()


def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker over TLS (rc={rc})")
    client.subscribe("security/+/finding")


def on_message(client, userdata, msg):
    segment = msg.topic.split("/")[1]
    try:
        finding = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        return

    source_ip = finding.get("source_ip")
    kind = finding.get("kind", "unknown")
    detail = finding.get("detail", "")

    print(f"[{segment}] {kind} from {source_ip}: {detail}")
    log_finding(segment, source_ip, kind, detail)

    if source_ip:
        now = datetime.now().timestamp()
        history = recent_findings_by_source[source_ip]
        history.append((segment, now))
        recent_findings_by_source[source_ip] = [
            (s, t) for s, t in history if now - t < config.CORRELATION_WINDOW_SECONDS
        ]

        distinct_segments = {s for s, _ in recent_findings_by_source[source_ip]}
        if len(distinct_segments) > 1:
            detail_msg = f"seen on segments: {', '.join(distinct_segments)}"
            print(f"ESCALATION: {source_ip} — lateral_movement_suspected ({detail_msg})")
            log_finding(segment, source_ip, "lateral_movement_suspected", detail_msg, escalated=True)


def main():
    init_db()
    client = mqtt.Client()
    client.username_pw_set(config.MQTT_USERNAME, config.MQTT_PASSWORD)
    client.tls_set(ca_certs=config.CA_CERT_PATH)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_HOST, config.MQTT_TLS_PORT, keepalive=30)

    print("Security correlator running. Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
