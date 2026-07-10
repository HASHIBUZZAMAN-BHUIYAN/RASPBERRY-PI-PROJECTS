#!/usr/bin/env python3
"""
Multi-Room Synced Audio System - Satellite Controller
-------------------------------------------------------------
Runs on each satellite Pi (the room's local Snapclient). A rotary
encoder adjusts THIS room's volume by calling the hub Pi's Snapserver
JSON-RPC control API over the network (Client.SetVolume) -- a real
cross-board control path, not just local playback volume. The push
button toggles mute. An attached OLED shows the current stream/track
info and this room's volume.

Wiring (BCM numbering):
    GPIO17 -> Rotary encoder CLK
    GPIO27 -> Rotary encoder DT
    GPIO22 -> Rotary encoder SW (push button, mute toggle)
    GPIO2/3 -> OLED SDA/SCL (I2C)
"""
import json
import socket
import time

import board
import busio
import adafruit_ssd1306
from PIL import Image, ImageDraw, ImageFont
import RPi.GPIO as GPIO

# --- Fill in for your setup ---
HUB_HOST = "192.168.1.50"   # the Snapserver (hub Pi 5) LAN address
HUB_RPC_PORT = 1705         # Snapcast's JSON-RPC control port
CLIENT_ID = "aa:bb:cc:dd:ee:ff"  # this satellite's Snapclient ID (find via `snapclient --list`)

ENCODER_CLK_PIN = 17
ENCODER_DT_PIN = 27
ENCODER_SW_PIN = 22

VOLUME_STEP_PERCENT = 3

GPIO.setmode(GPIO.BCM)
GPIO.setup(ENCODER_CLK_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(ENCODER_DT_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(ENCODER_SW_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)

i2c = busio.I2C(board.SCL, board.SDA)
oled = adafruit_ssd1306.SSD1306_I2C(128, 64, i2c)
font = ImageFont.load_default()

current_volume = 50
muted = False
_last_clk_state = GPIO.input(ENCODER_CLK_PIN)
_rpc_id = 0


def snapcast_rpc(method, params=None):
    """Sends a single JSON-RPC 2.0 request to the Snapserver control
    API over a raw TCP socket (Snapcast's control protocol is
    newline-delimited JSON-RPC, not HTTP) and returns the parsed
    response."""
    global _rpc_id
    _rpc_id += 1
    request = {"id": _rpc_id, "jsonrpc": "2.0", "method": method, "params": params or {}}

    with socket.create_connection((HUB_HOST, HUB_RPC_PORT), timeout=5) as sock:
        sock.sendall((json.dumps(request) + "\r\n").encode("utf-8"))
        response_raw = sock.makefile().readline()
    return json.loads(response_raw)


def set_hub_volume(percent, is_muted):
    """Tells the HUB (a different physical board) to change this
    satellite's volume -- the actual audio mixing/state lives there."""
    try:
        snapcast_rpc("Client.SetVolume", {
            "id": CLIENT_ID,
            "volume": {"percent": max(0, min(100, percent)), "muted": is_muted},
        })
    except (OSError, socket.timeout) as err:
        print(f"Failed to reach hub at {HUB_HOST}:{HUB_RPC_PORT}: {err}")


def get_stream_status():
    """Fetches current group/stream status from the hub for display."""
    try:
        resp = snapcast_rpc("Server.GetStatus")
        groups = resp.get("result", {}).get("server", {}).get("groups", [])
        for group in groups:
            for client in group.get("clients", []):
                if client.get("id") == CLIENT_ID:
                    stream_name = group.get("stream_status", "unknown")
                    return stream_name
        return "unknown"
    except (OSError, socket.timeout):
        return "hub unreachable"


def draw_display(stream_status):
    image = Image.new("1", (oled.width, oled.height))
    draw = ImageDraw.Draw(image)
    draw.text((0, 0), "Room Audio", font=font, fill=255)
    draw.text((0, 16), f"Stream: {stream_status}", font=font, fill=255)
    vol_label = "MUTED" if muted else f"{current_volume}%"
    draw.text((0, 32), f"Volume: {vol_label}", font=font, fill=255)
    oled.image(image)
    oled.show()


def handle_encoder_turn():
    """Standard quadrature decoding: compare CLK edge direction
    against DT's current level to determine turn direction."""
    global _last_clk_state, current_volume
    clk_state = GPIO.input(ENCODER_CLK_PIN)
    if clk_state != _last_clk_state:
        dt_state = GPIO.input(ENCODER_DT_PIN)
        if dt_state != clk_state:
            current_volume += VOLUME_STEP_PERCENT  # clockwise
        else:
            current_volume -= VOLUME_STEP_PERCENT  # counter-clockwise
        current_volume = max(0, min(100, current_volume))
        set_hub_volume(current_volume, muted)
    _last_clk_state = clk_state


def handle_mute_button():
    global muted
    if GPIO.input(ENCODER_SW_PIN) == GPIO.LOW:
        muted = not muted
        set_hub_volume(current_volume, muted)
        time.sleep(0.3)  # crude debounce


def main():
    print(f"Satellite controller running. Hub: {HUB_HOST}:{HUB_RPC_PORT}. Ctrl+C to exit.")
    last_display_refresh = 0
    try:
        while True:
            handle_encoder_turn()
            handle_mute_button()

            if time.time() - last_display_refresh > 3:
                draw_display(get_stream_status())
                last_display_refresh = time.time()

            time.sleep(0.005)  # fast poll for responsive encoder turning
    except KeyboardInterrupt:
        pass
    finally:
        oled.fill(0)
        oled.show()
        GPIO.cleanup()
        print("\nSatellite controller stopped.")


if __name__ == "__main__":
    main()
