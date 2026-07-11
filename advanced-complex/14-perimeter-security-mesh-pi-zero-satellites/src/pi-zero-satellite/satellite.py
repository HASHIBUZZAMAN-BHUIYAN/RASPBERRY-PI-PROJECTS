"""
Perimeter Security Mesh — Pi Zero W satellite node.

Deploy this identical script on every satellite with a different .env
(NODE_ID/credentials). PIR-triggered, low-res single-frame capture,
published to the hub over MQTT. Deliberately lightweight — no on-device
CV, since a Pi Zero W's single core can't spare it.
"""
import base64
import json
import os
import time

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

HUB_MQTT_HOST = os.getenv("HUB_MQTT_HOST", "localhost")
HUB_MQTT_PORT = int(os.getenv("HUB_MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "satellite_1")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "change-me")
NODE_ID = os.getenv("NODE_ID", "satellite_1")

PIR_PIN = 4
RETRIGGER_COOLDOWN_SECONDS = 10

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

try:
    from picamera2 import Picamera2
    PICAM_AVAILABLE = True
except ImportError:
    PICAM_AVAILABLE = False


def capture_snapshot_b64() -> str:
    if PICAM_AVAILABLE:
        camera = Picamera2()
        camera.configure(camera.create_still_configuration(main={"size": (640, 480)}))
        camera.start()
        time.sleep(0.3)
        path = "/tmp/satellite_snapshot.jpg"
        camera.capture_file(path)
        camera.stop()
    else:
        import cv2
        cam = cv2.VideoCapture(0)
        _, frame = cam.read()
        path = "/tmp/satellite_snapshot.jpg"
        cv2.imwrite(path, frame)
        cam.release()

    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def main():
    client = mqtt.Client(client_id=NODE_ID)
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.connect(HUB_MQTT_HOST, HUB_MQTT_PORT, keepalive=30)
    client.loop_start()

    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(PIR_PIN, GPIO.IN)

    print(f"Satellite '{NODE_ID}' running. Ctrl+C to stop.")
    last_trigger = 0.0
    try:
        while True:
            triggered = GPIO.input(PIR_PIN) == GPIO.HIGH if GPIO_AVAILABLE else False
            if triggered and (time.time() - last_trigger) > RETRIGGER_COOLDOWN_SECONDS:
                last_trigger = time.time()
                image_b64 = capture_snapshot_b64()
                payload = {"image_b64": image_b64, "ts": time.time()}
                client.publish(f"perimeter/{NODE_ID}/event", json.dumps(payload))
                print(f"[{NODE_ID}] motion event published")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        client.loop_stop()
        if GPIO_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
