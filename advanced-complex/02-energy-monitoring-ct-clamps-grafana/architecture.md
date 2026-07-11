# Architecture — Energy Monitoring System

## Diagram

```
CT clamp x8 ──> ADS1115 #1 (0x48, ch A0-A3)  ┐
                ADS1115 #2 (0x49, ch A0-A3)  ┼─> I2C bus ─> energy_sampler.py
ZMPT101B (AC V ref) ─────────────────────────┘                  │
                                                     RMS current + power calc
                                                                  │
                                                                  v
                                                        InfluxDB (bucket: energy)
                                                                  │
                                            ┌─────────────────────┼─────────────────────┐
                                            v                                           v
                                      Grafana dashboard                    alert_checker.py
                                      (live + historical)                  (threshold -> webhook)
```

## Component Roles

| Component | Role |
|---|---|
| ADS1115 (x2) | 16-bit ADC, gives enough resolution to resolve small AC current swings from CT clamps that a Pi GPIO can't read natively |
| `energy_sampler.py` | Bursts ~1kHz samples per channel over a mains cycle window, computes RMS current, combines with the voltage reference for real power (W) and power factor, writes one point/circuit/second to InfluxDB |
| InfluxDB | Time-series store; retention policy keeps high-resolution data for 30 days, downsampled continuous query keeps 1-year hourly rollups |
| Grafana | Read-only visualization layer, live gauges + historical graphs, provisioned via `dashboard/grafana_dashboard.json` |
| `alert_checker.py` | Independent polling loop against InfluxDB; decoupled from the sampler so alerting logic can change without touching the sampling hot path |

## Data Flow

1. Sampler reads all 8 ADS1115 channels in round-robin, each burst-sampled across a full 50/60Hz cycle.
2. RMS current per channel is computed from the burst; combined with the shared voltage reference sample (read concurrently) to get real power via `P = V_rms * I_rms * cos(phi)` (phase estimated from zero-crossing alignment).
3. One row per circuit is written to InfluxDB every second (`measurement=power_w`, tag=`circuit`).
4. Grafana queries InfluxDB directly — no data touches the sampler process after the write.
5. `alert_checker.py` runs an independent 30-second polling loop against InfluxDB's Flux API and fires a webhook POST if any circuit's rolling average exceeds its configured threshold.

## Concurrency Notes

The sampler is a single-process, tight round-robin loop (I2C bus is inherently serial, so no benefit to threading the ADC reads). The alert checker and Grafana are fully independent processes that only ever read from InfluxDB, so the sampler's hot loop is never blocked by dashboard or alerting activity.
