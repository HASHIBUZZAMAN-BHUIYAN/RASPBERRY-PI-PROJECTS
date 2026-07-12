# Architecture — Aquaponics Water Quality Controller

## Diagram

```
pH sensor ──┐
DO sensor ──┼─(ADS1115, I2C)──┐
TDS sensor ─┘                 │
DS18B20 (temp) ─(1-Wire)──────┼─> water_quality_controller.py
                                          │
                          ┌───────────────┼───────────────┐
                          v               v               v
                  pH dosing pumps    Aerator relay    SQLite (aquaponics.db)
                  (rate-limited,     (DO threshold)          │
                   cooldown-gated)                           v
                          │                          Flask dashboard + REST API
                          v
                  Alert LED/buzzer + webhook (on sustained out-of-bounds despite dosing)
```

## Component Roles

| Component | Role |
|---|---|
| ADS1115 | Shared ADC for the three analog sensors (pH, DO, TDS) |
| DS18B20 | Water temperature — also used to temperature-compensate the pH/DO readings, since both are temperature-sensitive |
| `water_quality_controller.py` | The closed-loop brain: reads all sensors, decides on dosing/aeration actions with rate-limiting/cooldown safety logic, logs everything |
| Dosing pumps | The chemistry-correcting actuators — deliberately pulsed in short bursts with a mandatory cooldown, since chemical dosing loops overshoot badly if allowed to run continuously against a slow-responding measurement |
| Aerator relay | DO-correcting actuator, simpler on/off logic than pH dosing since aeration doesn't have an "overshoot into danger" failure mode the way over-dosing pH chemicals does |
| SQLite (`aquaponics.db`) | Full history of readings and dosing/aeration actions with reasoning, for both operational review and troubleshooting |
| Flask dashboard/API | Read layer for live readings, historical trends, and the dosing-event log |

## Data Flow

1. Every polling cycle (e.g. every 30 seconds), the controller reads pH, DO, TDS (via ADS1115) and temperature (via DS18B20), temperature-compensating the pH/DO readings.
2. If pH is outside its safe band and the dosing cooldown period has elapsed, a short pulse of the appropriate pump (pH-up or pH-down) is triggered — never both directions in the same cycle, and never before the cooldown from the last dose has elapsed, regardless of how far out of range the reading is (a deliberate safety constraint against dosing runaway).
3. If DO is below its safe threshold, the aerator relay is enabled (simple hysteresis, no cooldown needed since over-aerating isn't a safety risk the way over-dosing chemicals is).
4. Every reading and every action (or lack of action, with reasoning like "in cooldown") is logged to `aquaponics.db`.
5. If pH or DO remains out of bounds for a sustained period *despite* active dosing/aeration (meaning automated correction isn't sufficient), a webhook alert fires — signaling a problem needing human intervention (e.g. a much larger chemistry shift, an empty dosing reservoir, or a hardware failure).
6. The dashboard/API reads `aquaponics.db` independently for live values, trend charts, and the dosing log.

## Concurrency Notes

The controller runs a single-threaded poll-decide-act-log loop — dosing safety here comes from the cooldown/rate-limit logic, not from concurrency management, since there's exactly one physical dosing system to coordinate at a time. The Flask dashboard/API is a fully separate process, reading only from SQLite, so it can never itself trigger a dosing action or interfere with the safety-critical control loop.
