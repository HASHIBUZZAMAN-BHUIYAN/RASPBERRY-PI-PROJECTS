# Architecture — Multi-Zone HVAC Balancer

## Diagram

```
ESP32 zone client 1 ─┐
ESP32 zone client 2 ─┼─(MQTT publish: hvac/<zone>/temp)─> Mosquitto broker (pi-hub)
ESP32 zone client N ─┘                                              │
                                                                     v
                                                        hvac_balancer.py (hub)
                                                          one PID loop per zone
                                                                     │
                                          ┌──────────────────────────┼──────────────────────────┐
                                          v                                                       v
                              hvac/<zone>/damper_duty                                  equipment demand aggregator
                              (published back to each zone)                            (any zone still calling for heat/cool?)
                                          │                                                       │
                                          v                                                       v
                              ESP32 damper servo positions                            Furnace/AC/blower relays (hub)
                                                                                                   │
                                                                                                   v
                                                                              SQLite (hvac.db) + Flask dashboard
```

## Component Roles

| Component | Role |
|---|---|
| ESP32 zone clients | Local temperature sensing + local damper actuation; dumb relative to the hub — they don't decide setpoints or run their own control loop |
| Mosquitto broker | Central bus between zone clients and the hub |
| `hvac_balancer.py` | Runs one independent PID controller per zone (output = damper duty-cycle 0-100%), plus an aggregator that decides whether central equipment should run at all |
| Equipment relays | The shared, central actuators (furnace, AC compressor, blower) — a resource all zones compete for/share |
| SQLite (`hvac.db`) | Per-zone temperature history and every equipment on/off transition (with short-cycle protection reasoning) |
| Flask dashboard | Per-zone temperature trend + current damper position, plus equipment run-time history |

## Data Flow

1. Each zone client publishes its local temperature every 1-2 minutes (retained) to `hvac/<zone>/temp`.
2. `hvac_balancer.py`, subscribed to `hvac/+/temp`, runs a per-zone PID controller comparing that zone's temperature against its configured setpoint, producing a 0-100% damper duty-cycle output.
3. That duty-cycle is published (retained) to `hvac/<zone>/damper_duty`; the zone client applies it to its local damper servo.
4. Separately, an aggregator loop checks whether *any* zone's PID output indicates active demand (heating or cooling needed); if so, and the equipment isn't already running, it energizes the appropriate relay (furnace or AC) plus the blower — subject to a minimum off-time to protect the equipment from short-cycling.
5. If no zone has active demand for a sustained period, the equipment is shut off.
6. Every zone temperature reading and every equipment state transition is logged to `hvac.db`; the dashboard reads it for trend charts and an equipment run-time log.

## Concurrency Notes

`hvac_balancer.py` runs each zone's PID update synchronously inside its MQTT `on_message` callback (cheap per-zone arithmetic, no threading needed). A separate lightweight thread runs the equipment aggregator/short-cycle-timer loop once per minute, reading the latest per-zone PID outputs from a shared, lock-guarded dict updated by the message callback.
