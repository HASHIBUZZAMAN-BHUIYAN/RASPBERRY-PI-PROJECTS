# Pi-hole Network Ad Blocker

Turns a Pi into a network-wide DNS sinkhole that blocks ads and trackers for every device on the LAN, plus a small companion Python script that pulls daily stats from Pi-hole's API and logs a summary report.

## Difficulty & Board

**Tier:** Intermediate
**Board:** Raspberry Pi 4B+ — Pi-hole is a lightweight, always-on DNS service; the 4B+'s lower idle power draw makes it a better fit than a Pi 5 for a 24/7 background appliance, matching the project brief's guidance to favor the 4B+ for this kind of "always-on service" build.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| Ethernet cable (recommended over Wi-Fi for a DNS server's reliability) | 1 |
| Network connection (home router) | — |

## Wiring / Connection Guide

N/A — software-only project. The Pi only needs a wired (preferred) or
wireless network connection to the home router; no GPIO/physical wiring
is involved.

## How It Works

Pi-hole itself is an install-once appliance: its official installer sets up `dnsmasq`/`FTL` as a DNS server that checks every DNS lookup on the network against community-maintained ad/tracker blocklists, returning a "blocked" (null) response for matches and forwarding everything else to an upstream resolver (e.g. Cloudflare or your ISP's DNS) as normal. Once every device's DNS is pointed at the Pi (either per-device or, more commonly, by setting the Pi as the DNS server in the router's DHCP settings), ads and trackers are blocked network-wide with no per-device software needed. `src/pihole_stats_report.py` is a small companion script that calls Pi-hole's local HTTP API to pull daily totals (queries, blocked count, block percentage, top blocked domain) and appends them to a CSV log — useful for tracking blocking effectiveness over time, since the built-in Pi-hole dashboard only shows a rolling recent window by default.

## Setup & Run

```bash
# 1. Install Pi-hole (official installer, does the actual DNS-server setup)
curl -sSL https://install.pi-hole.net | bash

# 2. Point your router's DHCP "DNS Server" setting at this Pi's static IP
#    (set a static/reserved IP for the Pi first, in your router's settings)

# 3. (Optional) run the companion stats-report script
sudo apt install -y python3-pip
pip3 install -r requirements.txt
python3 src/pihole_stats_report.py
```

`src/pihole_stats_report.py` expects `PIHOLE_API_TOKEN` to be set as an
environment variable (find yours in the Pi-hole admin UI under
Settings -> API/Web interface -> Show API token).

## Possible Extensions

- Add a second Pi running Pi-hole in "Unbound" recursive-resolver mode for full DNS privacy (no upstream third-party resolver at all).
- Set up Pi-hole + `keepalived` across two Pis for DNS redundancy so a single Pi failure doesn't take down the whole network's internet access.
- Extend the stats script to post a daily summary to a Slack/Discord webhook automatically.
