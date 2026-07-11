# Wiring — Multi-Camera NVR

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| GPIO17 | 11 | Camera 1 status LED anode (330 Ω to GND) |
| GPIO27 | 13 | Camera 2 status LED anode (330 Ω to GND) |
| GPIO22 | 15 | Camera 3 status LED anode (330 Ω to GND) |
| GPIO23 | 16 | Camera 4 status LED anode (330 Ω to GND) |
| USB 3.0 (via powered hub) | — | UVC webcams x4 |
| USB 3.0 | — | External SSD mounted at `/mnt/nvr` |

If using RTSP IP cameras instead of USB webcams, skip the USB wiring entirely — configure `CAMERA_SOURCES` in `src/config.py` with each camera's `rtsp://` URL. LEDs remain GPIO-wired regardless of camera transport.
