"""Shared configuration for the aquaponics water quality controller.

pH/DO sensor calibration constants below assume a two-point calibration
against pH 4.0/7.0 buffer solutions and a saturated-air DO reference —
replace with your own probe's calibration before trusting readings.
"""
import os
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "src/aquaponics.db"

PH_MIN = float(os.getenv("PH_MIN", "6.6"))
PH_MAX = float(os.getenv("PH_MAX", "7.4"))
DO_MIN_MGL = float(os.getenv("DO_MIN_MGL", "5.0"))

# Two-point calibration: (adc_voltage, ph_value) pairs
PH_CALIBRATION = [(2.53, 7.0), (3.05, 4.0)]
DO_CALIBRATION_SATURATED_VOLTAGE = 1.6   # voltage reading in fully-aerated reference water

POLL_INTERVAL_SECONDS = 30

PH_UP_PUMP_PIN = 17
PH_DOWN_PUMP_PIN = 27
AERATOR_RELAY_PIN = 22
ALERT_LED_PIN = 23
ALERT_BUZZER_PIN = 24

DOSE_PULSE_SECONDS = 2
DOSE_COOLDOWN_SECONDS = 600     # mandatory settling time between doses — prevents overshoot
SUSTAINED_ALERT_CYCLES = 10     # cycles out-of-bounds despite dosing before webhook fires

ALERT_WEBHOOK_URL = os.getenv("ALERT_WEBHOOK_URL", "")

DASHBOARD_PORT = 5000
