# Architecture — Local LLM Smart-Home Voice Hub

## Diagram

```
Microphone ─> wake-word thread ─> Vosk STT ─> LLM intent parser (Ollama, local)
                                                        │
                                                        v
                                            action_dispatcher.py
                                              │              │
                                      GPIO relay toggle   MQTT publish
                                    (lights/fan demo)   (other smart devices)
                                                        │
                                                        v
                                          SQLite audit log (commands.db)
                                                        │
                                                        v
                                          Flask dashboard (live activity feed)
```

## Component Roles

| Component | Role |
|---|---|
| Wake-word thread | Continuously listens on the mic at low CPU cost; only wakes the heavier STT/LLM pipeline on trigger |
| Vosk STT | Fully offline speech-to-text, no cloud dependency |
| Ollama LLM | Locally hosted small model constrained via system prompt to emit structured JSON intents rather than free text |
| `action_dispatcher.py` | Maps a validated intent to a concrete action (GPIO write or MQTT publish); rejects malformed/unrecognized intents safely |
| SQLite audit log | Records transcript, parsed intent, and action outcome for every interaction |
| Flask dashboard | Read-only polling view over the audit log |

## Data Flow

1. Wake-word thread runs continuously; on detection it signals the main pipeline and starts buffering audio.
2. Buffered audio (a few seconds after wake) is fed to Vosk for offline transcription.
3. The transcript is sent to the local Ollama model with a system prompt that requires JSON-only output matching a known intent schema.
4. The dispatcher validates the JSON against a whitelist of known `action` values before touching any GPIO pin or publishing to MQTT — unrecognized actions are logged as `rejected`, never executed blindly.
5. Every step (transcript, raw LLM output, validated intent, action result) is inserted as one row into `commands.db`.
6. The dashboard polls `/api/log` every few seconds to show a live feed, independent of the voice pipeline's process.

## Concurrency Notes

The wake-word listener runs in its own thread so the mic is never blocked while a previous command's LLM inference or TTS playback is still finishing. The dashboard is a fully separate process reading the same SQLite file (WAL mode), so restarting the dashboard never interrupts the voice pipeline.
