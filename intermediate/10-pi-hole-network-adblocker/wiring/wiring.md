# Wiring Notes — Pi-hole Network Ad Blocker

N/A — software-only project.

There is no GPIO or physical sensor/actuator wiring for this build. The
only "connection" is networking:

```
Raspberry Pi  --Ethernet (recommended) or Wi-Fi-->  Home Router
```

Give the Pi a static IP (or a DHCP reservation in your router), then
point your router's DHCP "DNS Server" setting at that IP so every device
on the network automatically uses Pi-hole for DNS resolution.
