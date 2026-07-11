# Architecture — Multi-Room Sensor Mesh

## Diagram

```
ESP32 node (kitchen)   ─┐
ESP32 node (bedroom)   ─┤
ESP32 node (living rm) ─┼─(MQTT publish, retained)─> Mosquitto broker (pi-hub)
ESP32 node (garage)    ─┤                                      │
ESP32 node (basement)  ─┘                                      │
                                                                 v
                                                    sensor_logger.py (subscriber)
                                                                 │
                                          ┌──────────────────────┼──────────────────────┐
                                          v                                              v
                                    SQLite (mesh.db)                          alert checker
                                    (every reading)                    (dead-node + out-of-range)
                                          │
                                          v
                                    Flask dashboard (per-room history, node health)
```

## Component Roles

| Component | Role |
|---|---|
| ESP32 nodes | Cheap, low-power sensor endpoints; publish-only, no inbound commands needed for this project |
| Mosquitto broker | Central bus; retained messages ensure the dashboard has a last-known value immediately after restart |
| `sensor_logger.py` | Subscribes to `sensors/#`, writes every reading to SQLite, and runs an alert-checker loop for dead-node/out-of-range detection |
| SQLite (`mesh.db`) | Time-series store, one row per reading per room |
| Flask dashboard | Reads `mesh.db` for live values, historical charts, and per-node last-seen health status |

## Data Flow

1. Each ESP32 node reads its local DHT22 + PIR every 30-60 seconds and publishes a JSON payload to `sensors/<room>/state` (retained).
2. `sensor_logger.py`, subscribed to `sensors/#`, receives each message and inserts a row into `mesh.db` tagged with the room parsed from the topic.
3. A background thread in the same process re-checks, every 60 seconds, the most recent timestamp per room; if a room hasn't reported within `NODE_TIMEOUT_SECONDS`, it's flagged `offline` in an `alerts` table.
4. The same thread checks the latest reading per room against configured min/max bounds (e.g. freezing temperature in a garage) and logs an `out_of_range` alert.
5. The dashboard queries `mesh.db` for current values, a historical chart per room, and the alerts table for node-health indicators.

## Concurrency Notes

`sensor_logger.py` runs the MQTT client's network loop and the periodic alert-checker on two threads within one process, sharing the SQLite connection through a lock (write volume is low — a handful of nodes reporting every 30-60s). The dashboard is a fully separate process/terminal reading the same database file.
