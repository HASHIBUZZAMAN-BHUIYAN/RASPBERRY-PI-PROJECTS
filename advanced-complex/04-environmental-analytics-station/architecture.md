# Architecture — Environmental Analytics Station

## Diagram

```
SCD41 (CO2)   ─> TCA9548A CH0 ┐
SGP40 (VOC)   ─> TCA9548A CH1 ┤
BME280 (T/H/P)─> TCA9548A CH2 ├─> I2C bus ─┐
VEML6075 (UV) ─> TCA9548A CH3 ┘            │
PMS5003 (PM) ──> UART ──────────────────────┼─> sensor_poller.py ─> SQLite (env.db)
Noise mic ─────> MCP3008 (SPI) ─────────────┘                            │
                                                                          v
                                                          Flask dashboard (Chart.js)
                                                          alert thread ─> status LED
```

## Component Roles

| Component | Role |
|---|---|
| TCA9548A | Solves the I2C address-collision problem — several of these sensor breakouts share the same fixed address, so each gets its own mux channel |
| `sensor_poller.py` | Single polling loop that selects a mux channel, reads that sensor, moves to the next; separate threads handle the UART (PM) and SPI (noise) sensors that aren't on the mux |
| SQLite (`env.db`) | Append-only time series, one row per sensor per poll cycle |
| Alert thread | Runs independently against the latest readings, comparing to configurable thresholds; drives the status LED and writes to an `alerts` table |
| Flask dashboard | Reads `env.db` for live values and historical graphs; entirely decoupled from the polling loop |

## Data Flow

1. Every 10 seconds, `sensor_poller.py` walks the mux channels 0-3, reading CO2, VOC, temp/humidity/pressure, and UV in sequence (I2C is inherently serial, so this is a simple round robin, not threaded).
2. A separate always-on thread reads PMS5003 UART frames as they arrive (the sensor pushes data continuously) and stores the latest PM2.5/PM10 values.
3. A third thread samples the MCP3008 SPI ADC for the noise sensor and computes a rolling dB estimate.
4. All three sources write to the same SQLite file through a single writer lock to avoid `database is locked` errors.
5. The alert thread wakes every 30 seconds, re-reads the latest row per metric, and compares against `config.THRESHOLDS`; a breach lights the LED and inserts an `alerts` row.
6. The Flask dashboard queries `env.db` on each page load / API call; it never talks to the sensors directly.

## Concurrency Notes

Three producer threads (I2C mux poller, UART reader, SPI reader) plus one alert-checker thread all write to SQLite through a shared `threading.Lock`-guarded connection, avoiding cross-thread `sqlite3` errors without needing a full queue/worker pattern (write volume here is low — under 1 write/sensor/10s).
