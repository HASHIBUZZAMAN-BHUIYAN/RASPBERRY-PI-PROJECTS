# Architecture — Distributed Sensor Hub with REST API

## Diagram

```
ESP32 node (DHT22) ──(Wi-Fi, HTTP POST + Bearer token)──────────────┐
                                                                      v
Arduino node (LM35) ──(USB-serial, line protocol)──> serial_bridge.py ┼──> FastAPI api.py (Pi hub)
                                                       (forwards as     │      │
                                                        HTTP POST +     │      v
                                                        its own token)  │  token-auth middleware
                                                                        │      │
                                                                        │      v
                                                                        │  SQLite (sensor_hub.db)
                                                                        │      │
                                                                        │      v
                                                                        └──> Flask dashboard (reads DB)
```

## Component Roles

| Component | Role |
|---|---|
| ESP32 node firmware | Reads DHT22, connects to Wi-Fi, POSTs directly to the hub's REST API with its bearer token — the "native networking" path |
| Arduino node firmware | Reads LM35, has no networking of its own, so it writes a simple `NODE_ID,SENSOR_TYPE,VALUE,UNIT` line to USB-serial every few seconds |
| `serial_bridge.py` (Pi hub) | Continuously reads the Arduino's serial lines, parses them, and POSTs them into the exact same REST endpoint the ESP32 uses, authenticating with the Arduino node's own bearer token — from the API's perspective, the Arduino "looks like" any other authenticated client |
| `api.py` (FastAPI, Pi hub) | The REST API + auth middleware + SQLite writer + query/analytics endpoint — the single ingestion point for both transport paths |
| SQLite (`sensor_hub.db`) | One `readings` table; node identity comes from the validated token, not a client-supplied field, so a node cannot spoof another node's identity |
| Flask dashboard (Pi hub) | Separate read-only process rendering recent readings per node |

## Data Flow

1. The ESP32 node reads its DHT22 every 30 seconds and sends `POST /api/v1/readings` directly over Wi-Fi with `Authorization: Bearer <ESP32_NODE_TOKEN>`.
2. The Arduino node reads its LM35 every 5 seconds and writes `arduino_node_1,temperature,23.4,C\n` to USB-serial.
3. `serial_bridge.py`, running continuously on the Pi and holding the serial port open, reads each line, parses it into the same JSON shape the API expects, and POSTs it to `/api/v1/readings` using the Arduino node's own bearer token (`ARDUINO_NODE_TOKEN`).
4. The FastAPI auth middleware validates the bearer token against the configured node tokens, resolving the token to a canonical `node_id` — the request body's `node_id` field is cross-checked against the token's owner, not trusted blindly, preventing one node's token from being used to inject readings under a different node's name.
5. Valid readings are inserted into `sensor_hub.db` with the resolved `node_id`, sensor type, value, unit, and server-side timestamp.
6. `GET /api/v1/analytics/summary` computes min/max/avg per node over a caller-specified time window directly from SQLite.
7. The Flask dashboard queries the same SQLite file (read-only) to render a recent-readings view per node.

## Concurrency Notes

FastAPI (via `uvicorn`) handles concurrent requests from both the ESP32 node and `serial_bridge.py` natively through its async request handling; SQLite writes go through a single connection with `check_same_thread=False` and a lock, which is sufficient at this project's modest two-node ingestion rate. `serial_bridge.py` runs as its own independent process/terminal so a REST API restart doesn't drop buffered Arduino serial data (the pyserial read loop keeps consuming the port regardless of API availability, retrying failed POSTs).
