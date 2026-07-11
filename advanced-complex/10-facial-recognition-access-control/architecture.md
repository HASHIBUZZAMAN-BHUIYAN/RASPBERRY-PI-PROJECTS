# Architecture — Facial-Recognition Access Control

## Diagram

```
Camera ─(continuous)─> face detection ─(on face found)─> 128-d embedding
                                                                │
                                                                v
                                              compare vs. enrolled_users.db embeddings
                                                                │
                                          ┌─────────────────────┼─────────────────────┐
                                          v  match                                    v  no match
                                   door strike relay (open)                    buzzer + red LED
                                          │                                            │
                                          └──────────────────────┬─────────────────────┘
                                                                  v
                                            SQLCipher-encrypted access_log.db (every attempt)
                                                                  │
                                                                  v
                                            Flask REST API (bearer-token) ─> /api/events, /api/enroll

Request-to-exit button ──> door strike relay (bypasses recognition entirely, always allows exit)
```

## Component Roles

| Component | Role |
|---|---|
| Face detection + embedding | `face_recognition` (dlib HOG or CNN detector) computes a 128-d vector per detected face; comparison is a simple Euclidean distance against enrolled vectors |
| `enrolled_users.db` | Stores name -> embedding vector pairs; unencrypted since it holds no access history, only reference embeddings |
| `access_log.db` (SQLCipher) | Encrypted-at-rest audit trail — every attempt's outcome, matched user (if any), distance score, and snapshot path |
| Door strike relay | The actual security-relevant actuator |
| Request-to-exit button | Hardware bypass so occupants can always exit without needing to be recognized (safety requirement for any access-controlled door) |
| Flask API | Token-authenticated remote review and enrollment; never itself holds door-relay control — enrollment writes only affect `enrolled_users.db` |

## Data Flow

1. `access_controller.py` continuously samples camera frames at a modest rate (2-3 fps is enough for a person approaching a door) looking for a face.
2. On detection, an embedding is computed and compared against every enrolled embedding; the closest match's distance is checked against `MATCH_THRESHOLD`.
3. Below threshold (match) -> relay energizes for `DOOR_OPEN_SECONDS`, green LED, `granted` event logged with the matched name.
4. Above threshold (no match) -> buzzer + red LED, `denied` event logged with `matched_user=None` and the closest distance for tuning reference.
5. Every event writes a snapshot image plus a row to the SQLCipher-encrypted `access_log.db`.
6. The Flask API (separate process) reads `access_log.db` using the same encryption key (from `.env`) for `/api/events`, and writes new entries to `enrolled_users.db` for `/api/enroll`.

## Concurrency Notes

Camera sampling and recognition run in the main loop of `access_controller.py` — recognition latency (a few hundred ms on a Pi 5) is acceptable at the "someone walking up to a door" pace, so no threading is required for the core loop. The Flask API runs as a separate process and only ever touches the SQLite files, never GPIO, keeping the security-critical path (camera -> recognition -> relay) isolated from web-facing code.
