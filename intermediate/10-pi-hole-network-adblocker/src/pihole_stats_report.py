#!/usr/bin/env python3
"""
Pi-hole Daily Stats Report
--------------------------------
Queries the local Pi-hole API for the day's blocking stats and appends
a summary row to a CSV log, since the built-in dashboard only shows a
rolling recent window by default.

No GPIO / physical wiring -- this is a pure networking/software script
that talks to Pi-hole's HTTP API over the local network.
"""
import csv
import os
import time

import requests

# Placeholder: set this to your Pi-hole admin API token (Settings ->
# API/Web interface -> Show API token in the Pi-hole dashboard), ideally
# via an environment variable rather than hardcoding it here.
PIHOLE_API_TOKEN = os.environ.get("PIHOLE_API_TOKEN", "YOUR_PIHOLE_API_TOKEN")
PIHOLE_HOST = os.environ.get("PIHOLE_HOST", "http://127.0.0.1")

CSV_PATH = os.path.join(os.path.dirname(__file__), "pihole_daily_stats.csv")


def ensure_csv_header():
    if not os.path.exists(CSV_PATH):
        with open(CSV_PATH, "w", newline="") as f:
            csv.writer(f).writerow(
                ["timestamp", "queries_today", "blocked_today",
                 "percent_blocked", "top_blocked_domain"]
            )


def fetch_summary():
    resp = requests.get(
        f"{PIHOLE_HOST}/admin/api.php",
        params={"summary": "", "auth": PIHOLE_API_TOKEN},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def fetch_top_blocked_domain():
    resp = requests.get(
        f"{PIHOLE_HOST}/admin/api.php",
        params={"topItems": 1, "auth": PIHOLE_API_TOKEN},
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    top_ads = data.get("top_ads", {})
    return next(iter(top_ads), "N/A")


def main():
    ensure_csv_header()
    summary = fetch_summary()
    top_domain = fetch_top_blocked_domain()

    row = [
        time.strftime("%Y-%m-%d %H:%M:%S"),
        summary.get("dns_queries_today", "N/A"),
        summary.get("ads_blocked_today", "N/A"),
        summary.get("ads_percentage_today", "N/A"),
        top_domain,
    ]

    with open(CSV_PATH, "a", newline="") as f:
        csv.writer(f).writerow(row)

    print("Pi-hole daily summary:")
    print(f"  Queries today:      {row[1]}")
    print(f"  Blocked today:      {row[2]}")
    print(f"  Percent blocked:    {row[3]}%")
    print(f"  Top blocked domain: {row[4]}")
    print(f"Logged to {CSV_PATH}")


if __name__ == "__main__":
    main()
