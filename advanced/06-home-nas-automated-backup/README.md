# Home NAS with Automated Backup

Turns a Pi with an attached USB hard drive into a network-accessible file share (Samba/NFS), plus a Python automation layer that runs scheduled `rsync` backups from other machines on the network, monitors the drive's health and free space, and alerts when something needs attention.

## Difficulty & Board

**Tier:** Advanced
**Board:** Raspberry Pi 4B+ — an always-on file server is a light, low-power 24/7 workload; the 4B+'s USB 3.0 ports are plenty fast for home-network file transfer speeds, and its lower idle power draw suits a service that never turns off, matching the project brief's guidance to favor the 4B+ for this kind of always-on service build.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 4B+ (with microSD card, power supply) | 1 |
| External USB 3.0 HDD/SSD (or two, for a mirrored backup target) | 1-2 |
| Powered USB hub (if the drive(s) need more current than the Pi's USB ports supply) | 1 |
| Network connection (Ethernet recommended for sustained transfer speed) | — |

## Wiring / Connection Guide

N/A — software-only project (no GPIO). The only physical "connection"
is the external drive(s) plugged into the Pi's USB 3.0 ports, and an
Ethernet cable to the router/switch:

```
Raspberry Pi USB 3.0 port ------> External HDD/SSD enclosure
Raspberry Pi Ethernet port -----> Router/switch
```

## How It Works

Samba (for Windows/macOS/Linux file-share access) and/or NFS (for Linux/other Pi clients) expose the mounted external drive as a network share — this is standard Linux service configuration, not something that needs custom Python. On top of that base NAS functionality, `src/backup_monitor.py` adds two automated jobs: a scheduled `rsync` job that pulls/pushes a configured set of source paths into dated backup folders on the NAS drive (keeping a rolling number of recent backups and pruning older ones), and a health-check job that monitors free disk space and (if `smartmontools` is installed) the drive's S.M.A.R.T. health status, sending an alert email/webhook if free space drops below a threshold or SMART reports a pre-failure warning — catching a dying drive before it takes your backups down with it.

## Setup & Run

```bash
sudo apt update
sudo apt install -y samba nfs-kernel-server smartmontools rsync python3-pip

# Mount the external drive persistently (edit /etc/fstab with its UUID -
# find it via `sudo blkid` - so it remounts automatically after reboot)

# Configure Samba: add a share block for your mount point to /etc/samba/smb.conf,
# then: sudo systemctl restart smbd

pip3 install -r requirements.txt
# Edit BACKUP_JOBS and ALERT_WEBHOOK_URL near the top of src/backup_monitor.py first
python3 src/backup_monitor.py
```

Run `backup_monitor.py` via cron or a systemd timer (e.g. nightly) rather
than leaving it running continuously, since backups are periodic by nature.

## Possible Extensions

- Add a second external drive and mirror backups across both (poor man's RAID1) for redundancy against a single drive failure.
- Add offsite backup by syncing the NAS's backup folder to a cloud object store (e.g. Backblaze B2) with `rclone`.
- Build a small web dashboard showing current free space, last backup times, and SMART health per drive.
