# Architecture — Home Automation Hub (Pi Cluster)

## Diagram

```
Zigbee devices (sensors/plugs) ─> Zigbee USB dongle ─> pi-zigbee-bridge ─┐
                                                                          │ MQTT publish
                                                                          v  zigbee/<device>/state
                                                              Mosquitto broker (pi-hub)
                                                                          │
                                                          ┌───────────────┼───────────────┐
                                                          v               v               v
                                              rules_engine.py    SQLite (home.db)   dashboard_app.py
                                              (subscribes to     (every state       (reads home.db,
                                              all state topics,   change + rule       serves analytics
                                              publishes           firing)             + manual override)
                                              home/<room>/<dev>/set
                                                          │
                                                          v MQTT publish
                                              pi-relay-node(s) (subscribe to their room's /set topics)
                                                          │
                                                          v GPIO
                                              Physical relay -> lamp/fan/appliance
                                                          │
                                                          v MQTT publish (status confirm)
                                              home/<room>/<device>/status ─> back to hub
```

## Component Roles

| Component | Role |
|---|---|
| Mosquitto broker (hub) | Central message bus all three Pi roles communicate through — the only thing every device needs network access to |
| `pi-zigbee-bridge/zigbee_bridge.py` | Translates Zigbee device events to MQTT state topics; isolates Zigbee-specific hardware/protocol quirks from the rest of the system |
| `pi-hub/rules_engine.py` | The automation brain — subscribes to all state topics, evaluates rules, publishes commands; also the single writer to `home.db` |
| `pi-hub/dashboard_app.py` | Read-only Flask analytics layer over `home.db`; also exposes a manual-override publish endpoint for direct user control outside of automation rules |
| `pi-relay-node/relay_node.py` | Thin MQTT-to-GPIO translator; deliberately dumb (no automation logic) so relay nodes are trivially replaceable/scalable |

## Data Flow

1. A Zigbee motion sensor trips; the Zigbee dongle reports it to `zigbee_bridge.py`, which publishes `{"motion": true}` to `zigbee/hallway_motion/state`.
2. `rules_engine.py` (subscribed to `zigbee/#`) evaluates its rule set — e.g. "if hallway motion and after sunset, publish `home/hallway/light/set = {"state": "on"}`".
3. The relay node assigned to the hallway (subscribed to `home/hallway/+/set`) receives the command, switches its GPIO relay, and publishes `home/hallway/light/status = {"state": "on"}` back.
4. `rules_engine.py` also subscribes to all `.../status` topics purely to log confirmed state changes into `home.db` (separate from the command it issued, so the log reflects reality, not intent).
5. `dashboard_app.py` queries `home.db` for historical charts and exposes `POST /api/override` for a human to publish a `.../set` command directly, bypassing rules.

## Concurrency Notes

Each of the three Pi roles is a fully independent OS process/machine, communicating only through MQTT — there is no shared memory or direct RPC between them. `rules_engine.py` itself runs an MQTT client loop plus a lightweight rule-evaluation callback per incoming message; SQLite writes are serialized through a single connection in that same process to avoid cross-thread contention.
