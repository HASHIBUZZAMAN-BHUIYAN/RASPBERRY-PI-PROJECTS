# Architecture — Perimeter Security Mesh

## Diagram

```
Satellite 1 (PIR+cam) ─┐
Satellite 2 (PIR+cam) ─┼─(MQTT publish: perimeter/<node_id>/event)─> Mosquitto broker (pi-hub)
Satellite N (PIR+cam) ─┘                                                       │
                                                                                 v
                                                                    correlator.py (hub)
                                                                                 │
                                              ┌──────────────────────────────────┼──────────────────────────────────┐
                                              v                                                                     v
                                  2+ satellites within window?                                        single satellite: HOG person-check
                                              │ yes                                                                  │ passes
                                              └──────────────────────────┬───────────────────────────────────────────┘
                                                                          v
                                                          Strobe + siren relay (hub) + SQLite log
                                                                          │
                                                                          v
                                                          Flask dashboard (multi-satellite timeline)
```

## Component Roles

| Component | Role |
|---|---|
| Satellite Pi Zero W | Cheap, low-power perimeter watch point; PIR gates the camera so it isn't capturing/publishing constantly |
| Mosquitto broker (hub) | Central bus for all satellite events |
| `correlator.py` | The escalation brain — holds a short rolling window of recent events per satellite and decides whether to treat activity as confirmed |
| HOG person-detector (hub-side) | Runs only when a single satellite reports, as extra confirmation before escalating on one data point |
| SQLite (`perimeter.db`) | Every raw event and every escalation decision |
| Flask dashboard | Chronological, cross-satellite timeline view |

## Data Flow

1. A satellite's PIR fires; it captures one frame, base64-encodes it, and publishes to `perimeter/<node_id>/event` with a timestamp.
2. The hub's `correlator.py` (subscribed to `perimeter/#`) appends the event to a per-node rolling deque and checks two escalation conditions:
   - **Multi-satellite correlation:** if any other satellite also reported within `CORRELATION_WINDOW_SECONDS`, escalate immediately (cheap, no CV needed — multiple independent PIRs firing together is a strong signal).
   - **Single-satellite confirmation:** otherwise, run the HOG person-detector on the received snapshot; escalate only if a person-shaped region is found.
3. On escalation, the hub energizes the strobe + siren relays for `ALARM_DURATION_SECONDS` and logs a `confirmed` row; all raw events are logged regardless as `raw` rows for the full timeline.
4. The dashboard queries `perimeter.db` for both raw and confirmed events, rendered on one chronological timeline grouped by satellite.

## Concurrency Notes

`correlator.py` runs the MQTT client loop and the rolling-window correlation check on message receipt (no separate polling thread needed — correlation happens synchronously in the `on_message` callback since it's cheap). The HOG check is the only CPU-heavier step, but is only invoked for single-satellite events, keeping the common multi-satellite escalation path fast.
