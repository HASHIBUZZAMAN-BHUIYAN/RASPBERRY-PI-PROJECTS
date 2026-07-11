"""Encrypted access-log database helper (SQLCipher via pysqlcipher3)."""
import config

try:
    from pysqlcipher3 import dbapi2 as sqlcipher
    SQLCIPHER_AVAILABLE = True
except ImportError:
    import sqlite3 as sqlcipher   # falls back to plain sqlite3 for local dev without SQLCipher installed
    SQLCIPHER_AVAILABLE = False


def get_access_log_conn():
    conn = sqlcipher.connect(config.ACCESS_LOG_DB_PATH)
    if SQLCIPHER_AVAILABLE:
        conn.execute(f"PRAGMA key='{config.DB_ENCRYPTION_KEY}';")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, outcome TEXT NOT NULL, matched_user TEXT,
            distance REAL, snapshot_path TEXT
        )
    """)
    conn.commit()
    return conn
