"""
Energy Monitor — CT clamp sampler.

Reads 8 CT clamps across two ADS1115 ADCs, computes RMS current and real
power per circuit, and writes results to InfluxDB once per second.
"""
import os
import time
import math

import board
import busio
import adafruit_ads1x15.ads1115 as ADS
from adafruit_ads1x15.analog_in import AnalogIn
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
from dotenv import load_dotenv

load_dotenv()

# --- Calibration (tune per clamp) ---
CT_RATIO = 30.0 / 1.0          # SCT-013-030: 30A : 1V at rated burden
BURDEN_OHMS = 33.0
ADC_VREF = 3.3
BIAS_VOLTS = 1.65              # mid-supply bias so AC swings don't clip negative
MAINS_VOLTAGE = 230.0          # nominal; replace with live ZMPT101B reading if wired
SAMPLES_PER_CYCLE = 60
MAINS_HZ = 50

CIRCUIT_NAMES = [
    "hvac", "water_heater", "kitchen", "laundry",
    "living_room", "bedrooms", "garage", "misc",
]

i2c = busio.I2C(board.SCL, board.SDA)
ads1 = ADS.ADS1115(i2c, address=0x48)
ads2 = ADS.ADS1115(i2c, address=0x49)
channels = [AnalogIn(ads1, getattr(ADS, f"P{i}")) for i in range(4)] + \
           [AnalogIn(ads2, getattr(ADS, f"P{i}")) for i in range(4)]

influx = InfluxDBClient(
    url=os.getenv("INFLUX_URL", "http://localhost:8086"),
    token=os.getenv("INFLUX_TOKEN"),
    org=os.getenv("INFLUX_ORG", "home"),
)
write_api = influx.write_api(write_options=SYNCHRONOUS)
bucket = os.getenv("INFLUX_BUCKET", "energy")


def read_rms_current(channel: AnalogIn) -> float:
    """Burst-sample one mains cycle and return RMS amps for that CT clamp."""
    sum_sq = 0.0
    period = 1.0 / MAINS_HZ
    dt = period / SAMPLES_PER_CYCLE
    for _ in range(SAMPLES_PER_CYCLE):
        volts = channel.voltage - BIAS_VOLTS
        amps = volts * CT_RATIO / (BURDEN_OHMS / 1000.0) / 1000.0
        sum_sq += amps * amps
        time.sleep(dt)
    return math.sqrt(sum_sq / SAMPLES_PER_CYCLE)


def sample_all_circuits() -> dict:
    readings = {}
    for name, ch in zip(CIRCUIT_NAMES, channels):
        i_rms = read_rms_current(ch)
        power_w = i_rms * MAINS_VOLTAGE * 0.95  # assumed power factor without live V ref
        readings[name] = {"current_a": round(i_rms, 3), "power_w": round(power_w, 1)}
    return readings


def main():
    print("Energy sampler running. Ctrl+C to stop.")
    try:
        while True:
            readings = sample_all_circuits()
            points = [
                Point("power_w")
                .tag("circuit", name)
                .field("watts", vals["power_w"])
                .field("amps", vals["current_a"])
                for name, vals in readings.items()
            ]
            write_api.write(bucket=bucket, record=points)
            total = sum(v["power_w"] for v in readings.values())
            print(f"Total: {total:.0f} W  |  " + ", ".join(
                f"{k}={v['power_w']:.0f}W" for k, v in readings.items()
            ))
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
