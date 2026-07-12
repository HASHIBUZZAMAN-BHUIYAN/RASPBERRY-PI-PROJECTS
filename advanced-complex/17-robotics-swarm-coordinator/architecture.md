# Architecture — Robotics Swarm Coordinator

## Diagram

```
                              swarm_coordinator.py (hub)
                              ┌─────────────────────────┐
                              │  task queue (waypoints)  │
                              │  fleet state (per rover) │
                              └─────────────────────────┘
                                    ▲             │
                     POST telemetry │             │ GET next-task
                                    │             ▼
              Rover 1 ◄─────────────┼─────────────► Rover 2 ◄──── ... Rover N
              (dead-reckoning nav,  │              (same code,
               ultrasonic avoid,    │               different ROVER_ID)
               IMU heading)         │
                                    ▼
                        fleet monitor thread (hub)
                        - flags unresponsive rovers
                        - reassigns their in-progress task
                                    │
                                    ▼
                        Flask dashboard (live top-down map)
```

## Component Roles

| Component | Role |
|---|---|
| Task queue (hub) | Simple FIFO of waypoints; each task is assigned to exactly one rover at a time |
| Rover nodes | Independent navigation units — poll for work, execute dead-reckoning movement toward the assigned waypoint, report back |
| Fleet monitor (hub) | Background thread tracking each rover's last-seen time; reassigns a task if its owning rover goes quiet for too long |
| Flask REST API (hub) | The only communication channel between hub and rovers — no direct rover-to-rover communication in this build |
| Flask dashboard | Reads the same in-memory fleet-state object the coordinator maintains, rendering a live top-down map |

## Data Flow

1. The hub's task queue starts pre-loaded with a list of waypoints (relative x/y meters from each rover's start position).
2. A rover, when idle, calls `GET /api/rovers/<rover_id>/next-task`; the hub assigns the next unclaimed waypoint and marks it "in progress" with that rover as owner.
3. The rover drives toward the waypoint using timed dead-reckoning (fixed motor duty cycle for a computed duration based on distance) with periodic IMU heading checks to correct drift, reactively steering around obstacles detected by its ultrasonic sensor.
4. Every few seconds, the rover POSTs `{"x": .., "y": .., "battery_pct": .., "status": "en_route"}` to `/api/rovers/<rover_id>/telemetry`; the hub updates its in-memory fleet-state dict and refreshes that rover's last-seen timestamp.
5. On arrival, the rover reports `status: "task_complete"`, and the hub marks the waypoint done and assigns the rover's next task on its next poll.
6. The fleet monitor thread runs every 10 seconds, checking each rover's last-seen timestamp; if it exceeds `ROVER_TIMEOUT_SECONDS`, the rover's in-progress task (if any) is returned to the queue for another rover to claim.

## Concurrency Notes

The hub's Flask app runs threaded to handle concurrent rover polls/telemetry POSTs; the task queue and fleet-state dict are guarded by a single `threading.Lock` since the request volume (a handful of rovers polling every few seconds) is low. Each rover runs a single-threaded loop: poll -> navigate -> report -> repeat, with the ultrasonic-based obstacle check interleaved into the navigation step rather than run on a separate thread (rover control loops here don't need to react faster than their own drive-timestep granularity).
