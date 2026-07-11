"""
Distributed ANPR Pi Cluster — worker node.

Deploy this identical script on each worker Pi with a different WORKER_ID
in .env. Long-polls the coordinator for OCR jobs, runs Tesseract locally,
and posts the result back. Stateless — safe to add/remove workers anytime.
"""
import base64
import os
import time

import cv2
import numpy as np
import pytesseract
import requests
from dotenv import load_dotenv

load_dotenv()

COORDINATOR_HOST = os.getenv("COORDINATOR_HOST", "localhost")
COORDINATOR_PORT = int(os.getenv("COORDINATOR_PORT", "5000"))
WORKER_TOKEN = os.getenv("WORKER_TOKEN", "dev-token-change-me")
WORKER_ID = os.getenv("WORKER_ID", "worker-1")

BASE_URL = f"http://{COORDINATOR_HOST}:{COORDINATOR_PORT}"
HEADERS = {"Authorization": f"Bearer {WORKER_TOKEN}"}


def fetch_job():
    try:
        resp = requests.get(f"{BASE_URL}/api/jobs/next", headers=HEADERS, timeout=20)
        if resp.status_code == 204:
            return None
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        print(f"Fetch job failed: {e}")
        return None


def ocr_plate(image_b64: str) -> str:
    img_bytes = base64.b64decode(image_b64)
    img_array = np.frombuffer(img_bytes, dtype=np.uint8)
    frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    config_str = "--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    return pytesseract.image_to_string(gray, config=config_str)


def post_result(job_id: str, text: str):
    try:
        requests.post(
            f"{BASE_URL}/api/jobs/{job_id}/result",
            json={"text": text, "worker_id": WORKER_ID},
            headers=HEADERS, timeout=10,
        )
    except requests.RequestException as e:
        print(f"Post result failed: {e}")


def main():
    print(f"Worker '{WORKER_ID}' running, coordinator at {BASE_URL}. Ctrl+C to stop.")
    try:
        while True:
            job = fetch_job()
            if not job:
                continue
            text = ocr_plate(job["image_b64"])
            print(f"[{WORKER_ID}] job {job['id']} -> '{text.strip()}'")
            post_result(job["id"], text)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
