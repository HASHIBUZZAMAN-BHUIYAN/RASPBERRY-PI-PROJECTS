# Wiring Notes — Home NAS with Automated Backup

N/A — software-only project. There is no GPIO wiring; the only physical
setup is cabling:

```
External HDD/SSD enclosure ------(USB 3.0)------> Raspberry Pi USB 3.0 port
Raspberry Pi Ethernet port ------(Ethernet)------> Router / network switch
```

Notes:
- Prefer a **powered** USB hub/enclosure for spinning HDDs — the Pi's
  USB ports may not reliably supply enough current for a drive that
  spins up under load, leading to random disconnects.
- Use USB 3.0 ports specifically (the blue ones on a 4B+) for the drive
  to get meaningful transfer speeds; USB 2.0 ports will bottleneck a
  fast drive significantly.
- If using two drives for a mirrored backup target, plug both into a
  powered hub rather than directly into the Pi to avoid exceeding the
  board's total USB power budget.
