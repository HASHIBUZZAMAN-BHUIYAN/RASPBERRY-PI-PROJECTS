#!/usr/bin/env python3
"""
Home NAS - Automated Backup & Health Monitor
---------------------------------------------------
Runs configured rsync backup jobs into dated, rotated backup folders
on the NAS drive, then checks free disk space and (if available)
S.M.A.R.T. drive health, sending a webhook alert if anything looks
wrong.

No GPIO -- this is a pure storage/networking automation script,
intended to run on a schedule (cron/systemd timer) rather than
continuously.
"""
import json
import os
import shutil
import subprocess
import time

import requests

# Each job: sync `source` into a dated subfolder under `dest_root`.
BACKUP_JOBS = [
    {"name": "documents", "source": "/mnt/network_share/documents", "dest_root": "/mnt/nas_drive/backups/documents"},
    {"name": "photos", "source": "/mnt/network_share/photos", "dest_root": "/mnt/nas_drive/backups/photos"},
]

KEEP_LAST_N_BACKUPS = 7  # rotate out older dated backup folders per job

FREE_SPACE_WARN_PERCENT = 15  # alert if free space drops below this percent
NAS_DRIVE_MOUNT = "/mnt/nas_drive"
NAS_DRIVE_DEVICE = "/dev/sda1"  # adjust to your actual drive device, see `lsblk`

ALERT_WEBHOOK_URL = "https://your-webhook-endpoint.example.com/alert"  # e.g. a Slack/Discord webhook


def send_alert(message):
    print(f"ALERT: {message}")
    if ALERT_WEBHOOK_URL.startswith("https://your-webhook"):
        return  # not configured -- skip the network call
    try:
        requests.post(ALERT_WEBHOOK_URL, json={"text": message}, timeout=10)
    except requests.RequestException as err:
        print(f"Failed to send webhook alert: {err}")


def run_backup_job(job):
    dated_folder = os.path.join(job["dest_root"], time.strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(dated_folder, exist_ok=True)

    result = subprocess.run(
        ["rsync", "-a", "--delete", f"{job['source']}/", dated_folder],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        send_alert(f"Backup job '{job['name']}' FAILED: {result.stderr[:500]}")
        return False

    print(f"Backup job '{job['name']}' completed -> {dated_folder}")
    return True


def rotate_old_backups(job):
    """Keeps only the most recent KEEP_LAST_N_BACKUPS dated folders."""
    dest_root = job["dest_root"]
    if not os.path.isdir(dest_root):
        return
    dated_folders = sorted(
        (f for f in os.listdir(dest_root) if os.path.isdir(os.path.join(dest_root, f)))
    )
    excess = len(dated_folders) - KEEP_LAST_N_BACKUPS
    for old_folder in dated_folders[:max(0, excess)]:
        shutil.rmtree(os.path.join(dest_root, old_folder))
        print(f"Pruned old backup: {old_folder}")


def check_free_space():
    usage = shutil.disk_usage(NAS_DRIVE_MOUNT)
    free_percent = (usage.free / usage.total) * 100
    print(f"NAS drive free space: {free_percent:.1f}%")
    if free_percent < FREE_SPACE_WARN_PERCENT:
        send_alert(f"NAS drive free space low: {free_percent:.1f}% remaining.")


def check_smart_health():
    """Uses smartmontools (must be installed: `sudo apt install smartmontools`)
    to check for pre-failure warnings on the drive."""
    try:
        result = subprocess.run(
            ["smartctl", "-H", NAS_DRIVE_DEVICE],
            capture_output=True, text=True, timeout=30,
        )
    except FileNotFoundError:
        print("smartctl not installed -- skipping SMART health check.")
        return

    if "PASSED" not in result.stdout:
        send_alert(f"SMART health check did not report PASSED for {NAS_DRIVE_DEVICE}:\n{result.stdout}")
    else:
        print(f"SMART health check: PASSED ({NAS_DRIVE_DEVICE})")


def main():
    print(f"Running NAS backup + health check at {time.strftime('%Y-%m-%d %H:%M:%S')}")

    for job in BACKUP_JOBS:
        if run_backup_job(job):
            rotate_old_backups(job)

    check_free_space()
    check_smart_health()

    print("Backup + health check run complete.")


if __name__ == "__main__":
    main()
