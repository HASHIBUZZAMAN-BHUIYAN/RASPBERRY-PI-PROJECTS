# Architecture — Multi-Camera NVR

## Components

- **Capture threads (x N cameras)** — one per camera, each owns a `cv2.VideoCapture` and continuously fills a fixed-length `collections.deque` ring buffer (acts as pre-roll storage).
- **Motion worker (x N cameras)** — reads the latest frame from its camera's buffer every ~100ms, runs `cv2.createBackgroundSubtractorMOG2` frame differencing, and raises a `motion_active` flag with a debounce/cooldown timer.
- **Clip writer (shared pool)** — when a camera's `motion_active` flag rises, a worker drains that camera's ring buffer (pre-roll frames) plus live frames into a `cv2.VideoWriter` MP4 until motion has been clear for `COOLDOWN_SECONDS`, then closes the file and writes a snapshot JPEG.
- **Event store** — SQLite (`nvr_events.db`), single writer at a time via a `queue.Queue` + dedicated DB-writer thread to avoid `sqlite3` cross-thread contention.
- **Flask dashboard** — separate process, reads the same SQLite file (WAL mode for concurrent read while the recorder writes) and serves the event grid + clip streaming.
- **GPIO status LEDs** — toggled by the motion worker directly (`RPi.GPIO`), one per camera.

## Data Flow

```
Camera 1 ─┐                                  ┌─> SQLite events.db (WAL) ─┐
Camera 2 ─┼─> capture thread ─> ring buffer ─┼─> motion worker ─> clip   │
Camera 3 ─┤   (per camera)      (pre-roll)    │   (MOG2 diff)     writer │
Camera 4 ─┘                                  └─> GPIO LED (recording)   │
                                                                          v
                                                            /mnt/nvr/*.mp4 + *.jpg
                                                                          |
                                                                          v
                                              Flask dashboard  <── reads events.db
                                              (HTTP :5000)     <── streams clip files
```

## Component Roles

| Component | Role |
|---|---|
| Capture thread | Keeps a rolling pre-roll buffer so clips include the seconds *before* motion was confirmed |
| Motion worker | Cheap per-frame test to avoid encoding video 24/7 |
| Clip writer | Owns file I/O for one clip at a time per camera; decoupled from the motion decision |
| Event store | Single source of truth for the dashboard; WAL mode lets Flask read while the recorder writes |
| Flask dashboard | Stateless read layer — safe to restart without affecting recording |

## Concurrency Notes

Each camera gets its own capture + motion thread pair (up to 4 pairs = 8 threads), plus one DB-writer thread and the Flask process itself. Ring buffers and the flag/queue objects are the only shared state between the capture and motion threads for a given camera; cross-camera state never overlaps, so no global lock is needed beyond the DB-writer queue.
