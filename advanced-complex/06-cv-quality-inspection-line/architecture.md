# Architecture — CV Quality-Inspection Line

## Diagram

```
Break-beam sensor ─(item present)─> trigger frame capture
                                            │
                                            v
                                  Pi Camera (Picamera2)
                                            │
                                            v
                              classifier.py (TFLite inference)
                                            │
                              ┌─────────────┼─────────────┐
                              v             v             v
                       Reject servo   SQLite (line.db)  pass/reject LED
                       (if defective)  (every inspection)
                                            │
                                            v
                                Flask dashboard (yield %, defect Pareto)
```

## Component Roles

| Component | Role |
|---|---|
| Break-beam sensor | Cheap, precise "item is centered now" trigger — avoids running the classifier on every camera frame around the clock |
| `classifier.py` | Wraps the TFLite interpreter; loads the model once, exposes a single `classify(frame) -> (label, confidence)` call |
| Reject servo | The closed-loop actuator — physically diverts a defective item off the line |
| SQLite (`line.db`) | Full inspection audit trail: timestamp, label, confidence, image path, actuator action |
| Flask dashboard | Aggregates `line.db` into yield rate and a defect-type breakdown (Pareto-style) |

## Data Flow

1. The break-beam sensor's GPIO interrupt fires the instant an item blocks the beam at the inspection zone.
2. On that trigger, one frame is grabbed from the camera and passed to the TFLite classifier.
3. The classifier returns a label (`good` or a specific defect class) and a confidence score.
4. If the label isn't `good` (or confidence is below `MIN_CONFIDENCE`, treated as "review needed"), the reject servo is actuated for `REJECT_SERVO_DURATION` seconds to divert the item; otherwise the pass LED blinks.
5. Every inspection — label, confidence, actuator action, and a saved JPEG (for rejects only, to save space) — is inserted into `line.db`.
6. The dashboard computes yield rate (`good` / total) and a defect-type count breakdown from `line.db` on each request.

## Concurrency Notes

Inspection is inherently sequential (one item at a time through the beam), so the core pipeline is a single-threaded event loop keyed off the GPIO interrupt callback — no threading is needed for correctness, only for not blocking the interrupt callback itself (the actual classify+log work is handed to a short-lived worker thread so a slow inference doesn't cause the GPIO callback to miss the *next* item's break-beam event on a fast line).
