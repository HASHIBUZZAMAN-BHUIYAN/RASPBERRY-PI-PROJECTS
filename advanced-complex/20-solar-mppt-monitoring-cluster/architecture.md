# Architecture — Solar MPPT Monitoring Cluster

## Diagram

```
ESP32 string monitor 1 (INA219) ─┐
ESP32 string monitor 2 (INA219) ─┼─(MQTT publish: solar/<string_id>/telemetry)─> Mosquitto broker (pi-hub)
ESP32 string monitor N (INA219) ─┘                                                          │
                                                                                             v
                                                                          solar_aggregator.py (hub)
                                                                                             │
                                          ┌──────────────────────────────────────────────────┼──────────────────────────────────────────────────┐
                                          v                                                                                                       v
                              InfluxDB (bucket: solar)                                                                        per-string relative-efficiency check
                                          │                                                                                     (vs. own time-of-day baseline & fleet)
                                          v                                                                                                       │
                              Flask dashboard (Chart.js)                                                                                          v
                              (live + historical per-string/total)                                                                    Alert log (SQLite/console)
```

## Component Roles

| Component | Role |
|---|---|
| ESP32 string monitors | Per-string voltage/current sensing at the DC side, before the charge controller |
| Mosquitto broker | Central bus for all string telemetry |
| `solar_aggregator.py` | Computes power per string, writes to InfluxDB, and maintains the rolling time-of-day baseline + fleet-relative efficiency check |
| InfluxDB | Time-series store for live and historical per-string/total output |
| Flask dashboard | Live gauges + historical charts, same visual role as project 02's Grafana dashboard but self-contained via Chart.js |

## Data Flow

1. Each ESP32 node reads its INA219 sensor and publishes `{"voltage_v": V, "current_a": I}` every 10-30 seconds to `solar/<string_id>/telemetry`.
2. `solar_aggregator.py` computes power (`P = V * I`) per string, writes it to InfluxDB, and updates that string's rolling per-time-of-day average (a simple bucketed EMA keyed by hour-of-day).
3. On each new reading, the string's power is compared against its own historical average for the current hour of day; if it's significantly lower (beyond a configurable ratio) *and* other strings are not showing a similarly-timed dip (which would suggest weather/cloud cover affecting the whole fleet equally), it's flagged as a possible fault specific to that string.
4. Flagged events are logged (console + optionally a simple SQLite table) for review; the dashboard highlights any string currently flagged.
5. The dashboard queries InfluxDB directly for live and historical per-string/total power, independent of the aggregator process.

## Concurrency Notes

`solar_aggregator.py` processes each incoming MQTT message synchronously in its `on_message` callback — the per-string baseline update and efficiency check are cheap dict/arithmetic operations, so no additional threading is required. The dashboard is a fully separate process, reading only from InfluxDB.
