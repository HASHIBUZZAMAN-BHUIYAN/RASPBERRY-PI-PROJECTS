"""Minimal centroid tracker for zone-local, ephemeral dwell-time estimation.

Not identity tracking in any biometric sense — IDs reset whenever a person
leaves the frame for more than a couple of missed frames, and are never
persisted or compared across zones/cameras.
"""
import time


class CentroidTracker:
    def __init__(self, match_distance_px: float, max_missed_frames: int = 5):
        self.match_distance_px = match_distance_px
        self.max_missed_frames = max_missed_frames
        self.next_id = 0
        self.tracks = {}  # id -> {"centroid": (x,y), "missed": n, "first_seen": t}

    def update(self, centroids: list) -> dict:
        now = time.time()
        unmatched = set(range(len(centroids)))
        updated_tracks = {}

        for track_id, track in self.tracks.items():
            best_match, best_dist = None, self.match_distance_px
            for idx in unmatched:
                dist = _distance(track["centroid"], centroids[idx])
                if dist < best_dist:
                    best_match, best_dist = idx, dist

            if best_match is not None:
                updated_tracks[track_id] = {
                    "centroid": centroids[best_match], "missed": 0, "first_seen": track["first_seen"],
                }
                unmatched.discard(best_match)
            elif track["missed"] < self.max_missed_frames:
                updated_tracks[track_id] = {**track, "missed": track["missed"] + 1}

        for idx in unmatched:
            updated_tracks[self.next_id] = {"centroid": centroids[idx], "missed": 0, "first_seen": now}
            self.next_id += 1

        self.tracks = updated_tracks
        return {tid: now - t["first_seen"] for tid, t in self.tracks.items() if t["missed"] == 0}


def _distance(a, b) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
