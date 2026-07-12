# Home Network Security Monitoring Mesh (Pi Cluster, TLS + Token Auth)

A hub Pi aggregates lightweight traffic-anomaly signals from several Pi "tap" nodes placed on different network segments/VLANs/rooms, correlating cross-segment anomalies (e.g. a device suddenly port-scanning multiple VLANs) into a unified security dashboard — all traffic between tap nodes and the hub is secured with MQTT over TLS plus a per-node token.

## Difficulty & Board

**Tier:** Advanced-Complex (multi-board, Pi cluster)
**Boards:**
- **Hub Pi (Pi 5)** — this repo's lead device: MQTT broker (TLS), cross-segment anomaly correlation, SQLite logging, Flask security dashboard.
- **Tap node Pis (Pi 4B+/Zero 2 W, x2+)** — each passively monitors traffic on its network segment (via a mirrored/span port or its own segment's gateway position), computes simple anomaly heuristics (port-scan detection, new-device detection, traffic-volume spikes), and publishes findings to the hub over MQTT+TLS.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 (hub) | 1 |
| Raspberry Pi 4B+ or Zero 2 W (tap node, x2+) | 2+ |
| Managed switch with port mirroring (per segment, for the tap to see segment traffic) | 1 per segment |

## Architecture

See [architecture.md](architecture.md). Data flow: each tap node runs a lightweight packet-capture loop (`scapy`) against its segment's mirrored traffic, applying simple heuristics — a single source IP touching many destination ports in a short window (port scan), a MAC address not seen before (new device), or a sudden jump in packets/sec (volume spike) — and publishes any finding to `security/<segment>/finding` over MQTT with TLS + a per-node token; the hub subscribes to all segments and runs a cross-segment correlator that escalates severity when the *same source* appears across multiple segments' findings within a short window (suggesting lateral movement rather than a one-off local anomaly); all findings and escalations are logged to SQLite for the dashboard.

## Wiring / Connection Guide

N/A for both hub and tap nodes — this is a network-monitoring project; tap nodes connect to their segment's mirrored/span switch port via Ethernet, no GPIO wiring involved.

## Networking / Protocol

- Mosquitto broker on the hub with TLS enabled (port 8883), per-node client certificate or token auth (`.env` + `certs/` — see setup).
- Topic scheme: `security/<segment>/finding` (tap -> hub).
- Flask dashboard on `https://<hub-ip>:5443` (self-signed cert acceptable for a home lab; use a real cert for anything else).

## Setup & Deployment (in order)

```bash
# 1. Hub Pi: generate TLS certs, configure Mosquitto for TLS + password auth
sudo apt install -y mosquitto mosquitto-clients
./src/pi-hub/generate_certs.sh    # creates a local CA + server cert for the broker
sudo cp src/pi-hub/mosquitto_tls.conf /etc/mosquitto/conf.d/security.conf
sudo systemctl restart mosquitto
pip3 install -r requirements.txt
cp src/pi-hub/.env.example src/pi-hub/.env
python3 src/pi-hub/correlator.py     # subscriber + cross-segment correlation + logging
python3 src/pi-hub/dashboard_app.py  # dashboard, separate terminal

# 2. Each tap node Pi (connected to its segment's mirror/span port)
sudo apt install -y tcpdump   # scapy needs raw socket permissions, run as root or with setcap
pip3 install -r requirements.txt
cp src/pi-tap-node/.env.example src/pi-tap-node/.env  # set HUB_MQTT_HOST, SEGMENT, cert path
sudo python3 src/pi-tap-node/tap_node.py
```

## Known Limitations / Production-Readiness Gaps

- Heuristics here are intentionally simple (port-scan/new-device/volume-spike) — a production IDS would want a proper signature/anomaly engine (e.g. Suricata) with this project's correlator layered on top of its alert feed instead of raw packet analysis.
- Running `scapy` packet capture requires elevated privileges (root or `CAP_NET_RAW`) — scope that capability tightly in any production install.
- Self-signed TLS certs are fine for a home lab; anything with real stakes should use a proper internal CA or public cert.

## Extension Ideas

- Swap the tap node's heuristics for a Suricata/Zeek instance and have the tap forward its structured alerts to the hub instead.
- Add automatic response (e.g. temporary switch port shutdown via SNMP) for high-confidence escalations.
- Feed correlated findings into the home automation hub project (11) to flash a warning light on active security events.
