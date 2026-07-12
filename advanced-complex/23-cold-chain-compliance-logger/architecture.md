# Architecture — Cold-Chain Compliance Logger

## Diagram

```
DS18B20 probe (unit 1) ─┐
DS18B20 probe (unit 2) ─┼─(shared 1-Wire bus)─> cold_chain_logger.py
DS18B20 probe (unit N) ─┘                              │
                                                        v
                                          threshold check ─> buzzer/LED + webhook (on breach)
                                                        │
                                                        v
                                    hash-chained SQLite (cold_chain.db)
                                    record[n].hash = SHA256(record[n-1].hash + record[n].data)
                                                        │
                                                        v
                                          api_server.py (REST, token-auth)
                                          /api/v1/audit/verify
                                          /api/v1/audit/export.csv
```

## Component Roles

| Component | Role |
|---|---|
| DS18B20 probes | Each has a unique factory ID, so many probes share one 1-Wire GPIO bus without addressing conflicts |
| `cold_chain_logger.py` | Polls every probe, checks thresholds, and appends hash-chained records — the core compliance-critical process |
| Hash chain | Each record stores `SHA256(previous_hash + canonical_record_string)`; verifying the chain means recomputing every hash in order and confirming it matches what's stored — any alteration to historical data breaks the chain from that point on |
| Local buzzer/LED | Immediate on-site alert independent of network availability |
| Webhook | Best-effort remote alert; failure to reach it does not affect the compliance record itself |
| REST API | Read/export/verify layer; strictly read-only against the compliance database — it never modifies historical records |

## Data Flow

1. Every `POLL_INTERVAL_SECONDS`, the logger reads all DS18B20 probes on the 1-Wire bus.
2. For each probe/unit, it checks the reading against that unit's configured safe range; a breach triggers the local buzzer/LED and a best-effort webhook POST.
3. Each reading is formatted into a canonical string (unit_id, timestamp, value, in a fixed order) and hashed together with the previous record's hash to produce this record's hash; both the data and the hash are inserted as a new row.
4. `GET /api/v1/audit/verify` walks every row in order, recomputing each hash from its data + the previous row's stored hash, and confirms it matches the row's own stored hash — reporting the first row (if any) where it doesn't, which pinpoints exactly where the chain was broken.
5. `GET /api/v1/audit/export.csv` produces an auditor-ready CSV for a given unit/time range, independent of the verification step.

## Concurrency Notes

The 1-Wire bus read (via the kernel's `w1-gpio`/`w1-therm` driver, exposed as files under `/sys/bus/w1/devices/`) is done sequentially per probe in `cold_chain_logger.py`'s single polling loop — 1-Wire is inherently a shared, serial bus, so no concurrency benefit from threading the probe reads themselves. The REST API runs as a fully separate process, only ever reading the SQLite file, so a dashboard/API restart or crash cannot affect the compliance-critical logging loop.
