# Architecture — Water Leak & Flow Monitoring System

## Diagram

```
Flow sensor (pulses) ─> GPIO interrupt ─> flow rate (L/min) ┐
Moisture probes x4 ────> digital poll ──────────────────────┼─> leak_guard.py (decision loop)
Pressure sensor ───────> MCP3008 (SPI) ──────────────────────┘         │
                                                          ┌─────────────┼─────────────┐
                                                          v             v             v
                                                    Shutoff valve   SQLite (leak.db)  Buzzer/LED
                                                    relay (close)                          │
                                                          │                                v
                                                          └──────────────────> Telegram alert (on trigger)

Manual button / api_server.py (POST /api/reopen-valve) ──> re-open valve (clears shutoff state)
```

## Component Roles

| Component | Role |
|---|---|
| Flow sensor + interrupt handler | Converts pulse frequency to L/min in real time without polling overhead |
| Moisture probes | Binary "wet detected" inputs at high-risk leak points — fastest possible trigger path |
| Pressure sensor | Cross-check signal: near-zero pressure while flow is expected suggests an upstream supply issue rather than a downstream leak |
| `leak_guard.py` | The closed-loop brain: evaluates all three signal types every cycle and decides whether to hold the valve open or command it shut |
| Shutoff valve relay | The physical actuator — this is what makes the loop "closed" rather than just informational |
| SQLite (`leak.db`) | Full history of flow/pressure readings and every shutoff event with its trigger reason |
| Telegram bot | Out-of-band alert channel independent of the local network being up (mobile data works even if Wi-Fi/router is the cause of an outage) |

## Data Flow

1. Flow sensor pulses are counted via `GPIO.add_event_detect` on both edges; every second the count is converted to L/min and reset.
2. Moisture probes and the pressure ADC are polled once per second in the same loop.
3. Decision rules run in priority order each cycle:
   - **Rule 1 (highest priority):** any moisture probe reads wet -> close valve immediately, reason=`moisture_detected`.
   - **Rule 2:** flow has been continuously non-zero for longer than `MAX_CONTINUOUS_FLOW_MINUTES` -> close valve, reason=`sustained_flow_timeout`.
   - **Rule 3:** flow > 0 expected (valve open) but pressure reads near zero -> log a `possible_upstream_failure` warning (does not close the valve, since this could also mean legitimate no-flow).
4. On any valve-close trigger: relay energizes, buzzer/LED activate, an event row is written to `leak.db`, and a Telegram message is sent with the reason and current readings.
5. The valve stays closed until the physical override button is pressed or `POST /api/reopen-valve` is called (both write a `valve_reopened` event and de-energize the relay).

## Concurrency Notes

The flow-pulse counter runs via a GPIO edge-interrupt callback (asynchronous relative to the main loop) that only increments a counter — cheap enough to never miss pulses. The main decision loop runs single-threaded at 1Hz since none of the three rules require sub-second response beyond what the interrupt-based pulse counting already provides.
