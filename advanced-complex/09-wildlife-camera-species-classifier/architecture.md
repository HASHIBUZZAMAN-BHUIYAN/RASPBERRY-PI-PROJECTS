# Architecture — Wildlife Camera Species Classifier

## Diagram

```
PIR sensor ─(interrupt)─> capture worker thread
                                  │
                     day/night check (LDR RC-timing)
                                  │
                    ┌─────────────┴─────────────┐
                    v                           v
            day-mode burst capture      night-mode: IR LEDs on -> burst capture
                    └─────────────┬─────────────┘
                                  v
                    sharpness scoring (Laplacian variance) -> best frame
                                  v
                    classifier.py (TFLite species model)
                                  v
                    SQLite (sightings.db) + saved image
                                  v
                    Flask dashboard (species tally, activity heatmap)
```

## Component Roles

| Component | Role |
|---|---|
| PIR sensor | Low-power trigger; camera pipeline only wakes on motion rather than running continuously |
| LDR RC-timing check | Cheap day/night determination without needing an ADC — measures capacitor charge time, which varies with ambient light resistance |
| Burst capture + sharpness scoring | Wildlife moves fast; capturing several frames and picking the sharpest (Laplacian variance) meaningfully improves classification accuracy over a single frame |
| `classifier.py` | TFLite species model wrapper — same interface pattern as project 06's defect classifier, different label set and input model |
| SQLite (`sightings.db`) | One row per confirmed sighting: species, confidence, image path, day/night mode, timestamp |
| Flask dashboard | Aggregates sightings into a species tally and time-of-day histogram |

## Data Flow

1. PIR interrupt fires -> capture worker thread starts (interrupt callback itself stays lightweight, per project 06's pattern).
2. Worker checks the LDR RC-timing value; if below the "dark" threshold, it energizes the IR illuminator LEDs before capturing.
3. A short burst (5-8 frames over ~1 second) is captured; each is scored with OpenCV's Laplacian-variance sharpness metric, and the sharpest is kept.
4. The kept frame is classified by the TFLite species model; if confidence is above `MIN_CONFIDENCE`, it's logged as a confirmed sighting, else logged as `unidentified` (image retained for manual review/model retraining).
5. Flask dashboard queries `sightings.db` for per-species counts and a day/night or hour-of-day breakdown.

## Concurrency Notes

Same pattern as project 06 (CV quality-inspection line): the PIR GPIO interrupt spawns a short-lived worker thread per trigger so a slow classification never causes a missed PIR event during a burst of animal activity. A simple in-flight flag prevents overlapping worker threads from fighting over the single camera resource if PIR re-triggers mid-capture.
