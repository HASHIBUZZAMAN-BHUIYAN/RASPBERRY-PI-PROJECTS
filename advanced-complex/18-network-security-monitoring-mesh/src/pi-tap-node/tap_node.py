"""
Network Security Monitoring Mesh — tap node.

Deploy this identical script on each tap node with a different .env
(SEGMENT/credentials/interface). Passively sniffs its segment's mirrored
traffic, runs simple anomaly heuristics, and publishes findings to the
hub over MQTT+TLS. Requires root or CAP_NET_RAW for packet capture.
"""
import json
import os
import time
from collections import defaultdict

import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from scapy.all import sniff, IP, TCP

load_dotenv()

HUB_MQTT_HOST = os.getenv("HUB_MQTT_HOST", "localhost")
HUB_MQTT_TLS_PORT = int(os.getenv("HUB_MQTT_TLS_PORT", "8883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "tap_node")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")
CA_CERT_PATH = os.getenv("CA_CERT_PATH", "src/pi-tap-node/ca.crt")
SEGMENT = os.getenv("SEGMENT", "default_segment")
CAPTURE_INTERFACE = os.getenv("CAPTURE_INTERFACE", "eth0")

PORT_SCAN_WINDOW_SECONDS = 10
PORT_SCAN_DISTINCT_PORT_THRESHOLD = 15
VOLUME_SPIKE_MULTIPLIER = 5.0

known_macs = set()
ports_by_source = defaultdict(list)   # source_ip -> [(port, timestamp)]
packet_count_window = []
baseline_pps = 5.0

client = None


def publish_finding(source_ip: str, kind: str, detail: str):
    payload = {"source_ip": source_ip, "kind": kind, "detail": detail}
    client.publish(f"security/{SEGMENT}/finding", json.dumps(payload))
    print(f"Finding: {kind} from {source_ip} — {detail}")


def check_port_scan(source_ip: str, dport: int):
    now = time.time()
    history = ports_by_source[source_ip]
    history.append((dport, now))
    ports_by_source[source_ip] = [(p, t) for p, t in history if now - t < PORT_SCAN_WINDOW_SECONDS]

    distinct_ports = {p for p, _ in ports_by_source[source_ip]}
    if len(distinct_ports) > PORT_SCAN_DISTINCT_PORT_THRESHOLD:
        publish_finding(source_ip, "port_scan", f"{len(distinct_ports)} distinct ports in {PORT_SCAN_WINDOW_SECONDS}s")
        ports_by_source[source_ip] = []  # reset to avoid re-firing every packet


def check_new_device(mac: str, source_ip: str):
    if mac and mac not in known_macs:
        known_macs.add(mac)
        if len(known_macs) > 1:  # don't fire for the very first device seen after startup
            publish_finding(source_ip, "new_device", f"new MAC address seen: {mac}")


def check_volume_spike():
    global baseline_pps
    now = time.time()
    packet_count_window.append(now)
    while packet_count_window and now - packet_count_window[0] > 1.0:
        packet_count_window.pop(0)

    current_pps = len(packet_count_window)
    if current_pps > baseline_pps * VOLUME_SPIKE_MULTIPLIER and baseline_pps > 0:
        publish_finding("segment_wide", "volume_spike", f"{current_pps} pps vs baseline {baseline_pps:.1f}")
    baseline_pps = 0.98 * baseline_pps + 0.02 * current_pps


def handle_packet(pkt):
    check_volume_spike()
    if IP in pkt:
        source_ip = pkt[IP].src
        mac = pkt.src if hasattr(pkt, "src") else None
        check_new_device(mac, source_ip)
        if TCP in pkt:
            check_port_scan(source_ip, pkt[TCP].dport)


def main():
    global client
    client = mqtt.Client()
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.tls_set(ca_certs=CA_CERT_PATH)
    client.connect(HUB_MQTT_HOST, HUB_MQTT_TLS_PORT, keepalive=30)
    client.loop_start()

    print(f"Tap node for segment '{SEGMENT}' running on {CAPTURE_INTERFACE}. Ctrl+C to stop.")
    try:
        sniff(iface=CAPTURE_INTERFACE, prn=handle_packet, store=False)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        client.loop_stop()


if __name__ == "__main__":
    main()
