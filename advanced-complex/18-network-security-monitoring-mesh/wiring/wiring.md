# Wiring — Network Security Monitoring Mesh

N/A — this is a network-monitoring project with no GPIO wiring on either the hub or tap nodes.

Each tap node Pi connects via Ethernet to its network segment's mirrored/SPAN port on a managed switch, so it can passively observe that segment's traffic without being inline. The hub Pi only needs a normal network connection to reach the tap nodes' MQTT publishes.
