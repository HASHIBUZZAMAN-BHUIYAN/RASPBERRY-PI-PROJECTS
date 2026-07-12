# Cold-Chain Temperature Compliance Logger

A production-grade compliance system for food/pharma cold storage: multiple DS18B20 probes across several fridge/freezer/storage units are logged continuously to a tamper-evident, hash-chained audit trail (so a compliance auditor — or a court, in the worst case — can verify records weren't altered after the fact), with instant threshold-breach alerting and a REST API for exporting audit-ready reports.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board flagship)
**Board:** Raspberry Pi 4B+ — this is an I/O- and reliability-focused workload (many 1-Wire probes, continuous logging, an always-on hashing/audit process), not a compute-heavy one; a 4B+ is the right fit.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ | 1 |
| DS18B20 waterproof temperature probes (1-Wire, one per monitored unit) | 4-10 |
| 4.7kΩ pull-up resistor (1-Wire bus) | 1 |
| Buzzer + status LED (local alert) | 1 each |
| UPS HAT or battery backup (recommended — see limitations) | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: all DS18B20 probes share a single 1-Wire bus (each has a unique factory-programmed ID, no addressing conflicts); a polling loop reads every probe every `POLL_INTERVAL_SECONDS` and appends a record to a hash-chained SQLite table — each record's stored hash is `SHA256(previous_record_hash + this_record's_data)`, so altering or deleting any historical record breaks the chain from that point forward, and a verification pass can detect exactly where tampering occurred; a threshold checker compares each unit's reading against its configured safe range and immediately sounds a local buzzer/LED plus a webhook alert on breach; a REST API (token-authenticated) exposes current readings, historical data, and a chain-verification endpoint plus a CSV compliance-report export.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO4 | 7 | DS18B20 data bus (all probes in parallel, 4.7kΩ pull-up to 3.3V) |
| 3.3V / GND | 1 / 9 | DS18B20 power + pull-up reference, GND |
| GPIO17 | 11 | Local alert buzzer |
| GPIO27 | 13 | Local alert LED |

## Networking / Protocol

- REST API on `http://<pi-ip>:8000`, bearer-token auth (`.env`) required for all endpoints (this data is compliance-sensitive).
- `GET /api/v1/units/current` — latest reading per monitored unit.
- `GET /api/v1/units/<unit_id>/history?hours=` — historical readings.
- `GET /api/v1/audit/verify` — runs the hash-chain verification and reports whether it's intact (and where it breaks, if not).
- `GET /api/v1/audit/export.csv?unit_id=&start=&end=` — compliance-report CSV export.
- Webhook POST on any threshold breach (`.env` holds `WEBHOOK_URL`).

## Setup & Deployment

```bash
sudo raspi-config nonint do_onewire 0
pip3 install -r requirements.txt
cp .env.example .env   # set API_TOKEN, WEBHOOK_URL, per-unit thresholds

python3 src/cold_chain_logger.py   # 1-Wire polling + hash-chained logging + local alerts
python3 src/api_server.py          # REST API, separate terminal
```

## Known Limitations / What Would Be Needed for Production

- The hash chain proves *internal consistency* (no record was altered/deleted without detection) — it does not prove the readings themselves were accurate at capture time; pair with periodic probe calibration checks for full audit confidence.
- A single Pi is a single point of failure for a compliance-critical system — a real deployment should add a UPS (to survive brief power loss without gaps in the log) and consider a redundant second logger.
- No off-device backup of the audit database in this minimal build — add scheduled encrypted backups to off-site storage so a device failure doesn't destroy the compliance record.

## Extension Ideas

- Add a scheduled job that periodically pushes the SQLite database (or just its running chain-tip hash) to an external, append-only store (e.g. a write-once S3 bucket) as a stronger tamper-evidence anchor.
- Add door-open sensors per unit to correlate temperature excursions with door events for root-cause analysis.
- Generate a signed PDF compliance report (not just CSV) suitable for direct auditor handoff.
