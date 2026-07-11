# Wiring — Distributed ANPR Pi Cluster

## Coordinator Pi

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI port | — | Camera Module ribbon cable |
| GPIO18 (PWM0) | 12 | Gate servo signal |
| GPIO23 | 16 | Access-granted LED (+330 Ω to GND) |
| GPIO24 | 18 | Access-denied LED (+330 Ω to GND) |

## Worker Pis

N/A — compute-only cluster nodes, network + power only, no GPIO wiring.
