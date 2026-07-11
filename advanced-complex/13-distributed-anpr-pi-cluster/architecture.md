# Architecture — Distributed ANPR Pi Cluster

## Diagram

```
Camera (coordinator) ─> frame capture ─> candidate-region detection (contours)
                                                    │
                                                    v
                                    in-memory job queue (coordinator)
                                                    │
                              ┌─────────────────────┼─────────────────────┐
                              v                     v                     v
                        Worker Pi 1            Worker Pi 2           Worker Pi N
                        (long-poll job,        (long-poll job,       (long-poll job,
                         Tesseract OCR,          Tesseract OCR,        Tesseract OCR,
                         POST result)            POST result)          POST result)
                              │                     │                     │
                              └─────────────────────┼─────────────────────┘
                                                    v
                                    coordinator: validate plate format,
                                    check allow-list, actuate gate servo
                                                    │
                                                    v
                                    SQLite (anpr.db) + Flask dashboard
```

## Component Roles

| Component | Role |
|---|---|
| Coordinator's candidate-region step | Cheap pre-filter so the cluster only does expensive OCR on plausible plate-shaped crops, not every pixel of every frame |
| In-memory job queue | Decouples "finding work" (coordinator) from "doing work" (workers); a `queue.Queue`-backed structure with job IDs |
| Worker Pi(s) | Stateless compute — pull a job, OCR it, post the result, repeat; horizontally scalable by adding more worker Pis |
| Coordinator's result handler | Validates OCR text against a plate-format regex and an allow-list before ever touching the gate servo — a bad OCR read cannot open the gate on its own |
| SQLite (`anpr.db`) | Full audit trail: raw OCR text, validated plate (if any), which worker processed it, gate action taken |
| Flask dashboard | Recognition log, allow-list editor, per-worker throughput (jobs/minute) for capacity planning |

## Data Flow

1. Coordinator captures a frame, finds plate-shaped candidate regions via contour + aspect-ratio filtering, and enqueues each crop as a job (base64 JPEG + job ID).
2. Any available worker's long-poll `GET /api/jobs/next` call is satisfied with the next queued job (workers block briefly if none is queued, then retry).
3. The worker crops are OCR'd locally via Tesseract (`pytesseract`), and the worker POSTs `{"text": "...", "worker_id": "..."}` back to `/api/jobs/<id>/result`.
4. The coordinator validates the returned text against a plate-format regex (e.g. `^[A-Z]{2,3}[0-9]{3,4}$`, adjust for your region) and checks it against the allow-list.
5. A valid, allow-listed plate triggers the gate servo and a `granted` log row; anything else logs `denied`/`invalid_format` without actuating the gate.
6. The dashboard queries `anpr.db` for the log and groups by `worker_id` for throughput stats.

## Concurrency Notes

The coordinator's Flask app handles concurrent worker long-polls via threaded request handling (`threaded=True`); the in-memory job queue and allow-list are guarded by a single `threading.Lock` since job volume here (one gate camera) is low enough that lock contention is a non-issue. Each worker Pi runs a simple single-threaded fetch-OCR-post loop — parallelism comes from running more worker *processes/machines*, not more threads per worker.
