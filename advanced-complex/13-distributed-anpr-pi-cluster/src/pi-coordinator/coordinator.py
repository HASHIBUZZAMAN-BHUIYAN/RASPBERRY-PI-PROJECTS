"""
Distributed ANPR Pi Cluster — coordinator.

Owns the camera and candidate-plate detection, serves a REST job queue for
worker Pis to pull OCR work from, validates returned text against a plate
format + allow-list, and actuates the gate servo on a valid match. Also
serves the dashboard.
"""
import base64
import queue
import sqlite3
import threading
import time
import uuid
from datetime import datetime
from functools import wraps

import cv2
from flask import Flask, jsonify, request, render_template

import config

try:
    from picamera2 import Picamera2
    PICAM_AVAILABLE = True
except ImportError:
    PICAM_AVAILABLE = False

try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except (ImportError, RuntimeError):
    GPIO_AVAILABLE = False

app = Flask(__name__, template_folder="../../dashboard/templates")

job_queue: "queue.Queue[dict]" = queue.Queue()
pending_jobs = {}
worker_stats = {}
state_lock = threading.Lock()
servo_pwm = None


def require_worker_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("Authorization") != f"Bearer {config.WORKER_TOKEN}":
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, raw_text TEXT, plate TEXT, worker_id TEXT, action TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def find_candidate_regions(frame) -> list:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    crops = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if w * h < config.MIN_CANDIDATE_AREA or h == 0:
            continue
        aspect = w / h
        if config.CANDIDATE_ASPECT_RATIO_RANGE[0] <= aspect <= config.CANDIDATE_ASPECT_RATIO_RANGE[1]:
            crops.append(frame[y:y + h, x:x + w])
    return crops


def enqueue_job(crop) -> str:
    job_id = str(uuid.uuid4())
    _, buf = cv2.imencode(".jpg", crop)
    job = {"id": job_id, "image_b64": base64.b64encode(buf).decode("ascii")}
    with state_lock:
        pending_jobs[job_id] = job
    job_queue.put(job)
    return job_id


def open_gate():
    if GPIO_AVAILABLE:
        servo_pwm.ChangeDutyCycle(9)  # ~90 degrees, adjust for your servo
        GPIO.output(config.GRANTED_LED_PIN, GPIO.HIGH)
    time.sleep(config.GATE_OPEN_SECONDS)
    if GPIO_AVAILABLE:
        servo_pwm.ChangeDutyCycle(2.5)  # ~0 degrees
        GPIO.output(config.GRANTED_LED_PIN, GPIO.LOW)


def log_result(raw_text, plate, worker_id, action):
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "INSERT INTO log (ts, raw_text, plate, worker_id, action) VALUES (?,?,?,?,?)",
        (datetime.now().isoformat(), raw_text, plate, worker_id, action),
    )
    conn.commit()
    conn.close()


@app.route("/api/jobs/next")
@require_worker_token
def api_jobs_next():
    try:
        job = job_queue.get(timeout=15)
        return jsonify(job)
    except queue.Empty:
        return jsonify({}), 204


@app.route("/api/jobs/<job_id>/result", methods=["POST"])
@require_worker_token
def api_jobs_result(job_id):
    data = request.get_json(force=True)
    raw_text = (data.get("text") or "").strip().upper().replace(" ", "")
    worker_id = data.get("worker_id", "unknown")

    with state_lock:
        pending_jobs.pop(job_id, None)
        worker_stats[worker_id] = worker_stats.get(worker_id, 0) + 1

    if config.PLATE_REGEX.match(raw_text):
        if raw_text in config.ALLOW_LIST:
            open_gate()
            log_result(raw_text, raw_text, worker_id, "granted")
        else:
            if GPIO_AVAILABLE:
                GPIO.output(config.DENIED_LED_PIN, GPIO.HIGH)
                time.sleep(1)
                GPIO.output(config.DENIED_LED_PIN, GPIO.LOW)
            log_result(raw_text, raw_text, worker_id, "denied_not_on_allowlist")
    else:
        log_result(raw_text, None, worker_id, "invalid_format")

    return jsonify({"status": "processed"})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/log")
def api_log():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM log ORDER BY ts DESC LIMIT 100").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/workers")
def api_workers():
    with state_lock:
        return jsonify(dict(worker_stats))


def capture_loop():
    if PICAM_AVAILABLE:
        camera = Picamera2()
        camera.configure(camera.create_still_configuration())
        camera.start()
    else:
        camera = cv2.VideoCapture(0)

    while True:
        frame = camera.capture_array() if PICAM_AVAILABLE else camera.read()[1]
        if frame is None:
            time.sleep(0.5)
            continue
        for crop in find_candidate_regions(frame):
            enqueue_job(crop)
        time.sleep(1)


def main():
    global servo_pwm
    init_db()

    if GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(config.GATE_SERVO_PIN, GPIO.OUT)
        GPIO.setup(config.GRANTED_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(config.DENIED_LED_PIN, GPIO.OUT, initial=GPIO.LOW)
        servo_pwm = GPIO.PWM(config.GATE_SERVO_PIN, 50)
        servo_pwm.start(2.5)

    threading.Thread(target=capture_loop, daemon=True).start()
    print("Coordinator running. Ctrl+C to stop.")
    app.run(host="0.0.0.0", port=config.DASHBOARD_PORT, threaded=True)


if __name__ == "__main__":
    main()
