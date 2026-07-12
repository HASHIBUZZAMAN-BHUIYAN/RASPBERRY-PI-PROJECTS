"""Shared configuration for the robotics swarm coordinator hub."""
import os
from dotenv import load_dotenv

load_dotenv()

API_TOKEN = os.getenv("API_TOKEN", "dev-token-change-me")
API_PORT = 5000

ROVER_TIMEOUT_SECONDS = int(os.getenv("ROVER_TIMEOUT_SECONDS", "30"))
FLEET_CHECK_INTERVAL_SECONDS = 10

# Initial waypoint queue, relative (x, y) meters from each rover's start point
INITIAL_WAYPOINTS = [
    {"x": 2.0, "y": 0.0}, {"x": 2.0, "y": 2.0}, {"x": 0.0, "y": 2.0},
    {"x": -2.0, "y": 2.0}, {"x": -2.0, "y": 0.0}, {"x": 0.0, "y": -2.0},
]
