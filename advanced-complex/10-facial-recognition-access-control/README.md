# Facial-Recognition Smart Access & Presence Logging Station

A door-access controller that recognizes enrolled household/staff faces via on-device face-embedding comparison, actuates a door strike relay for recognized faces, rejects unknowns, and keeps an encrypted, tamper-evident audit log of every access attempt — exposed through a token-authenticated REST API for remote review.

## Difficulty & Board

**Tier:** Advanced-Complex (single-board)
**Board:** Raspberry Pi 5 — face detection + 128-d embedding computation per frame is noticeably faster than a 4B+, keeping the door-open latency low.

## Components

| Component | Qty |
|---|---|
| Raspberry Pi 5 | 1 |
| Pi Camera Module 3 | 1 |
| Electric door strike + relay | 1 |
| Green/red access-result LEDs | 2 |
| Buzzer (denied-access alert) | 1 |
| Push button (request-to-exit, inside) | 1 |

## Architecture

See [architecture.md](architecture.md). Data flow: the camera continuously looks for a face in the frame; on detection, a 128-dimension face embedding is computed (`face_recognition` library, dlib-based) and compared against an enrolled-users embedding database; a match above the similarity threshold actuates the door-strike relay and logs a `granted` event, while a non-match logs `denied` and sounds the buzzer; every event's embedding distance, timestamp, and a snapshot are written to an encrypted-at-rest SQLite database (SQLCipher) for audit purposes; a Flask REST API (bearer-token auth) exposes recent access events and lets an admin enroll new faces remotely.

## Wiring / Connection Guide

| Raspberry Pi Pin (BCM) | Physical Pin | Connects To |
|---|---|---|
| CSI camera port | — | Camera Module ribbon cable |
| GPIO18 | 12 | Door strike relay |
| GPIO23 | 16 | Access-granted LED (green) |
| GPIO24 | 18 | Access-denied LED (red) |
| GPIO25 | 22 | Denied-access buzzer |
| GPIO4 | 7 | Request-to-exit button (inside, always allows exit) |

## Networking / Protocol

- Flask REST API on `http://<pi-ip>:5000`, bearer-token auth (`Authorization: Bearer <token>`).
- `GET /api/events?hours=` — recent access attempts (granted/denied, timestamp, matched user if any).
- `POST /api/enroll` — multipart image + `name` field to enroll a new face (auth required).
- `DELETE /api/users/<name>` — remove an enrolled user (auth required).

## Setup & Run

```bash
sudo apt install -y python3-opencv python3-picamera2 cmake
pip3 install -r requirements.txt   # face_recognition depends on dlib; expect a longer build on first install
cp .env.example .env               # set API_TOKEN, DB_ENCRYPTION_KEY

python3 src/enroll_face.py --name "Alice" --image alice.jpg   # one-time enrollment, or via API
python3 src/access_controller.py   # camera + recognition + door relay + logging
python3 src/api_server.py          # REST API, separate terminal
```

## Known Limitations / Production-Readiness Gaps

- Face recognition alone is not liveness-checked — a printed photo could potentially fool it; a production deployment should add liveness detection (blink/motion challenge) or pair with a second factor (PIN/badge) for higher-security doors.
- SQLCipher encryption-at-rest protects the audit log if the SD card/drive is physically removed, but the running process still holds the key in memory — full hardware security would need a TPM/secure element.
- Single camera angle; poor lighting or extreme angles reduce match confidence — consider IR illumination for consistent nighttime performance.

## Extension Ideas

- Add liveness detection (eye-blink challenge or short motion prompt) before granting access.
- Integrate with the multi-camera NVR project (01) so a denied attempt also triggers a clip save from a secondary overview camera.
- Add a mobile push notification (e.g. via ntfy.sh or Pushover) for every denied attempt.
