"""
Building Occupancy Analytics Platform — per-zone detection workers.

One thread per camera zone: throttled-frame-rate TFLite person detection
plus a lightweight centroid tracker for dwell-time estimation, writing
counts to InfluxDB on a fixed interval.
"""
import threading
import time

import cv2
import numpy as np
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

try:
    from tflite_runtime.interpreter import Interpreter
except ImportError:
    from tensorflow.lite.python.interpreter import Interpreter

import config
from tracker import CentroidTracker

influx = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)
write_api = influx.write_api(write_options=SYNCHRONOUS)


class ZoneWorker:
    def __init__(self, zone_name: str, source):
        self.zone_name = zone_name
        self.source = source
        self.tracker = CentroidTracker(config.TRACK_MATCH_DISTANCE_PX)
        self.interpreter = Interpreter(model_path=config.MODEL_PATH)
        self.interpreter.allocate_tensors()
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()

    def detect_people(self, frame) -> list:
        h, w = frame.shape[:2]
        input_h, input_w = self.input_details[0]["shape"][1:3]
        resized = cv2.resize(frame, (input_w, input_h))
        input_data = np.expand_dims(resized, axis=0).astype(np.uint8)

        self.interpreter.set_tensor(self.input_details[0]["index"], input_data)
        self.interpreter.invoke()

        boxes = self.interpreter.get_tensor(self.output_details[0]["index"])[0]
        classes = self.interpreter.get_tensor(self.output_details[1]["index"])[0]
        scores = self.interpreter.get_tensor(self.output_details[2]["index"])[0]

        centroids = []
        for box, cls, score in zip(boxes, classes, scores):
            if int(cls) == config.PERSON_CLASS_ID and score > config.MIN_CONFIDENCE:
                ymin, xmin, ymax, xmax = box
                cx = ((xmin + xmax) / 2) * w
                cy = ((ymin + ymax) / 2) * h
                centroids.append((cx, cy))
        return centroids

    def run(self):
        cap = cv2.VideoCapture(self.source)
        last_write = 0.0
        frame_interval = 1.0 / config.DETECTION_FPS

        while True:
            ok, frame = cap.read()
            if not ok:
                time.sleep(1)
                continue

            centroids = self.detect_people(frame)
            dwell_times = self.tracker.update(centroids)

            now = time.time()
            if now - last_write >= config.WRITE_INTERVAL_SECONDS:
                count = len(dwell_times)
                avg_dwell = sum(dwell_times.values()) / count if count else 0.0
                write_api.write(
                    bucket=config.INFLUX_BUCKET,
                    record=Point("occupancy").tag("zone", self.zone_name)
                    .field("person_count", count).field("avg_dwell_seconds", avg_dwell),
                )
                print(f"[{self.zone_name}] count={count} avg_dwell={avg_dwell:.0f}s")
                last_write = now

            time.sleep(frame_interval)


def main():
    workers = [ZoneWorker(zone, src) for zone, src in config.CAMERA_ZONES.items()]
    threads = [threading.Thread(target=w.run, daemon=True) for w in workers]
    for t in threads:
        t.start()

    print(f"Occupancy workers running for {len(workers)} zone(s). Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
