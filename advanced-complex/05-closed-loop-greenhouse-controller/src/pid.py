"""Minimal PID controller used for temperature time-proportioning control."""
import time


class PID:
    def __init__(self, kp: float, ki: float, kd: float, output_limits=(0.0, 1.0)):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.output_min, self.output_max = output_limits
        self._integral = 0.0
        self._last_error = 0.0
        self._last_time = None

    def reset(self):
        self._integral = 0.0
        self._last_error = 0.0
        self._last_time = None

    def update(self, setpoint: float, measured: float) -> float:
        now = time.time()
        error = setpoint - measured
        dt = (now - self._last_time) if self._last_time else 1.0
        dt = max(dt, 1e-3)

        self._integral += error * dt
        derivative = (error - self._last_error) / dt

        output = self.kp * error + self.ki * self._integral + self.kd * derivative
        output = max(self.output_min, min(self.output_max, output))

        self._last_error = error
        self._last_time = now
        return output
