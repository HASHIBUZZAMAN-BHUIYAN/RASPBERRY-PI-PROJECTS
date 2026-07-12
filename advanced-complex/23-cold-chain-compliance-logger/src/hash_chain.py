"""Hash-chain helpers for tamper-evident record logging.

Each record's stored hash = SHA256(previous_record_hash + canonical_data).
Altering or deleting any historical record breaks the chain from that
point forward, which verify_chain() detects and pinpoints.
"""
import hashlib

GENESIS_HASH = "0" * 64


def canonical_record_string(ts: str, unit_id: str, temp_c: float) -> str:
    return f"{ts}|{unit_id}|{temp_c:.3f}"


def compute_hash(previous_hash: str, record_str: str) -> str:
    return hashlib.sha256((previous_hash + record_str).encode()).hexdigest()


def verify_chain(rows: list) -> dict:
    """rows: list of (ts, unit_id, temp_c, stored_hash), in insertion order."""
    previous_hash = GENESIS_HASH
    for i, (ts, unit_id, temp_c, stored_hash) in enumerate(rows):
        record_str = canonical_record_string(ts, unit_id, temp_c)
        expected_hash = compute_hash(previous_hash, record_str)
        if expected_hash != stored_hash:
            return {"valid": False, "broken_at_row": i, "ts": ts, "unit_id": unit_id}
        previous_hash = stored_hash
    return {"valid": True, "rows_verified": len(rows)}
