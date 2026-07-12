# Architecture — Network Security Monitoring Mesh

## Diagram

```
Segment A mirror port ─> Tap node A (scapy heuristics) ─┐
Segment B mirror port ─> Tap node B (scapy heuristics) ─┼─(MQTT+TLS publish: security/<segment>/finding)─> Mosquitto (TLS, hub)
Segment N mirror port ─> Tap node N (scapy heuristics) ─┘                                                            │
                                                                                                                        v
                                                                                                        correlator.py (hub)
                                                                                                                        │
                                                                                  ┌──────────────────────────────────────┼──────────────────────────────────────┐
                                                                                  v                                                                               v
                                                                    same source IP across 2+ segments?                                              single-segment finding only
                                                                                  │ yes                                                                          │
                                                                                  v                                                                               v
                                                                    escalate: "lateral_movement_suspected"                                              log as segment-local finding
                                                                                  │                                                                               │
                                                                                  └──────────────────────────────────────┬──────────────────────────────────────┘
                                                                                                                          v
                                                                                                        SQLite (security.db) + Flask dashboard
```

## Component Roles

| Component | Role |
|---|---|
| Tap node | Passive per-segment traffic observer; runs simple, cheap heuristics locally rather than shipping raw packet captures to the hub (bandwidth + privacy conscious) |
| Mosquitto (TLS) | Encrypted, authenticated transport between tap nodes and the hub — appropriate given the sensitivity of security findings |
| `correlator.py` | Cross-segment pattern matcher — the key value-add over any single tap node in isolation: the same source appearing in multiple segments' findings is a much stronger signal than any one finding alone |
| SQLite (`security.db`) | All findings (segment-local and escalated) with source/segment/kind/timestamp |
| Flask dashboard | Security event timeline, filterable by segment and severity |

## Data Flow

1. Each tap node passively observes its segment's mirrored traffic via `scapy` and maintains short rolling windows for port-scan detection (distinct destination ports per source IP), new-device detection (MAC address allow-list diffing), and volume-spike detection (packets/sec vs. a rolling baseline).
2. Any heuristic firing publishes a finding (`{"source_ip": .., "kind": .., "detail": ..}`) to `security/<segment>/finding` over the TLS-secured MQTT connection.
3. The hub's `correlator.py`, subscribed to `security/#`, logs every finding to `security.db` and additionally checks: has this same `source_ip` also produced a finding on a *different* segment within `CORRELATION_WINDOW_SECONDS`? If so, it logs an escalated `lateral_movement_suspected` event.
4. The dashboard queries `security.db` for both raw findings and escalations, filterable by segment/time range.

## Concurrency Notes

Each tap node runs its packet-capture loop and heuristic checks in a single process (scapy's sniff callback model is inherently single-threaded per capture handle, which is sufficient at typical home/small-office segment traffic volumes). The hub's correlator processes findings synchronously in its MQTT `on_message` callback, checking recent cross-segment history held in a small in-memory dict — a design that scales to the modest number of segments/findings expected here without needing a dedicated stream-processing framework.
