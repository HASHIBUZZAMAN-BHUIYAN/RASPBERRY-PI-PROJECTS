# Architecture — Multi-Zone Irrigation Controller

## Diagram

```
ESP32 zone node 1 ─┐
ESP32 zone node 2 ─┼─(MQTT publish, retained, then deep sleep)─> Mosquitto broker (pi-hub)
ESP32 zone node N ─┘                                                        │
                                                                             v
                                                          irrigation_scheduler.py (hub)
                                                                             │
                                          ┌──────────────────────────────────┼──────────────────────────────────┐
                                          v                                                                     v
                              Weather API (rain forecast check)                                    Rain sensor (local override, optional)
                                          │                                                                     │
                                          └──────────────────────────────────┬──────────────────────────────────┘
                                                                             v
                                              decision: water zone? (moisture low AND no rain expected)
                                                                             │
                                                          ┌──────────────────┴──────────────────┐
                                                          v                                       v
                                                  Zone valve relay (open)                SQLite (irrigation.db)
                                                          │                                       │
                                                          v                                       v
                                                  (timed close after                    Flask dashboard (per-zone
                                                   zone's configured duration)           moisture history + log)
```

## Component Roles

| Component | Role |
|---|---|
| ESP32 zone nodes | Battery-friendly soil-moisture endpoints; deep-sleep between readings so a single battery/small solar panel lasts a season |
| Mosquitto broker | Central bus; retained messages mean the hub always has a last-known moisture value even between a node's sleep cycles |
| `irrigation_scheduler.py` | The closed-loop brain — evaluates each zone at its scheduled window against moisture + rain data, opens/closes the appropriate valve relay |
| Weather API | Primary rain-forecast signal; used because most irrigation lines don't otherwise know "is it about to rain" |
| Rain sensor (optional) | Local hardware fallback/cross-check independent of network/API availability |
| SQLite (`irrigation.db`) | Moisture history per zone plus every watering decision and its reasoning |
| Flask dashboard | Per-zone moisture trend charts and a log of watered/skipped cycles with reasons |

## Data Flow

1. Each ESP32 zone node wakes on its timer, reads its capacitive soil probe, publishes `{"moisture_pct": X}` to `irrigation/<zone>/moisture` (retained), and returns to deep sleep.
2. `irrigation_scheduler.py` maintains a scheduler loop that, at each zone's configured watering window (from `.env`/config), reads that zone's latest retained moisture value.
3. It checks the configured weather API for a rain-probability forecast, and the local rain sensor if wired, before deciding whether to water.
4. If moisture is below `MOISTURE_TARGET_PCT` and no rain is expected/detected, the zone's relay opens for `ZONE_WATER_DURATION_MINUTES`, then closes automatically via a timer.
5. Every decision (watered or skipped, and why) is logged to `irrigation.db` alongside the moisture reading that triggered it.
6. The dashboard queries `irrigation.db` for per-zone moisture history and the watering log.

## Concurrency Notes

The scheduler runs a single-threaded loop checking each zone's watering window once per minute; valve-close-after-duration is handled via `threading.Timer` per zone so multiple zones can be mid-cycle without blocking the main scheduling loop. MQTT message receipt (updating the latest-moisture cache) runs on the MQTT client's own thread, decoupled from the scheduling loop via a lock-guarded dict.
