# Architecture — Closed-Loop Greenhouse Controller

## Diagram

```
DHT22 x3 (zones) ─┐
BH1750 (light)   ─┼─> sensor_reader threads ─> shared state (lock-guarded)
Soil moisture x3 ─┘                                    │
                                                        v
                                          control_loop.py (every 10s)
                                          PID: temperature -> heater/fan
                                          hysteresis: humidity -> humidifier
                                          hysteresis: soil moisture -> (future: irrigation valve)
                                          schedule + light level -> grow-lights
                                                        │
                                          ┌─────────────┼─────────────┐
                                          v                           v
                                    Relay bank (GPIO)          SQLite (greenhouse.db)
                                                                       │
                                                                       v
                                                        Flask REST API + dashboard
                                                        (token-auth setpoint overrides)
```

## Component Roles

| Component | Role |
|---|---|
| Sensor-reader threads | Each sensor type polls at its own natural rate and writes into a shared `SharedState` object |
| `control_loop.py` | The actual closed-loop brain — reads shared state, computes PID (temperature) and hysteresis (humidity/soil) outputs, drives relays, logs every decision |
| Relay bank | Physical actuation — heater, fan, humidifier, grow-lights |
| SQLite (`greenhouse.db`) | Records every sensor snapshot and control decision for later analysis/tuning |
| Flask API | Runs as its own process; remote read of current state + authenticated setpoint override. Does not touch GPIO directly — writes desired setpoints into a `setpoints` SQLite table that the control loop reads on its next cycle |

## Data Flow

1. Sensor threads (inside `control_loop.py`) update an in-process `SharedState` object roughly once per second (DHT22 is a slower ~2s sensor; BH1750/soil ADC are near-instant).
2. Every 10 seconds, the control loop reads a consistent snapshot of `SharedState` (via a shared lock), computes:
   - PID output for temperature -> proportional heater/fan duty (approximated with time-proportioning relay control since these are simple on/off relays, not variable-output).
   - Hysteresis band for humidity -> humidifier on/off.
   - Time-of-day + light-level schedule -> grow-lights on/off.
3. Relay states are written to GPIO and logged to SQLite (`greenhouse.db`) alongside the sensor snapshot that produced them.
4. Before each cycle, the control loop also reads the `setpoints` table in `greenhouse.db` for any pending override written by the Flask API process, applies it in memory, and clears the pending flag.
5. The Flask API process reads `greenhouse.db` (WAL mode) for `/api/state` and `/api/history`, and inserts a new row into `setpoints` for `POST /api/setpoint` — it never touches GPIO or the control loop's in-memory state directly.

## Concurrency Notes

The control loop's sensor threads and the control cycle itself share `SharedState` in-process via a `threading.Lock`. The Flask API is a fully separate process/terminal, decoupled from the control loop through SQLite (WAL mode permits the API's reads to run concurrently with the control loop's writes) — so restarting the dashboard/API never interrupts active climate control.
