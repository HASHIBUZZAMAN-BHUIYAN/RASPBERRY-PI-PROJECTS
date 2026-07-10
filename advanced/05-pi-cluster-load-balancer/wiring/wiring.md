# Wiring Notes — Pi Cluster Load-Balancing Demo

Networking (all nodes):
```
Load Balancer Pi  --Ethernet-->  Switch  <--Ethernet--  Worker Pi 1
                                    ^  <--Ethernet--     Worker Pi 2
                                    ^  <--Ethernet--     Worker Pi 3
```

Per **worker** Pi only (the balancer Pi has no GPIO wiring):
```
Raspberry Pi                    Busy Indicator LED
------------                    --------------------
GPIO17 (pin 11) ---[330R]-------> Anode (+)
GND    (pin 6)  ------------------> Cathode (-)
```

Notes:
- Give every Pi a static IP (or a DHCP reservation) so the balancer's
  `WORKER_ADDRESSES` list stays valid across reboots.
- Wired Ethernet is strongly recommended over Wi-Fi for a cluster demo —
  it keeps inter-node latency low and consistent, which matters when
  comparing load-balancing behavior.
- Since every worker uses the same GPIO17 pin for its own busy LED,
  wire each worker Pi identically — there's no cross-board GPIO wiring
  between nodes, only Ethernet.
