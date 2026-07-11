"""
Closed-Loop Greenhouse Climate Controller — main control process.

Runs sensor-reader threads feeding a shared, lock-guarded state object, a
10-second PID/hysteresis control cycle driving the relay bank, and logs
every decision to SQLite. Picks up remote setpoint overrides written by
api_server.py (a separate process) via the `setpoints` table.
"""
import sqlite3
import threading
import time
from datetime import datetime

import config
from pid import PID

try:
    import RPi.GPIO as GPIO
    import adafruit_dht
    import board
    import busio
    import digitalio
    from adafruit_mcp3xxx.mcp3008 import MCP3008
    from adafruit_mcp3xxx.analog_in import AnalogIn
    import adafruit_bh1750
    HARDWARE_AVAILABLE = True
except (ImportError, RuntimeError, NotImplementedError):
    HARDWARE_AVAILABLE = False


class SharedState:
    def __init__(self):
        self.lock = threading.Lock()
        self.temperature_c = 22.0
        self.humidity_pct = 55.0
        self.soil_moisture_pct = {"zone1": 40.0, "zone2": 40.0, "zone3": 40.0}
        self.light_lux = 500.0
        self.relay_state = {k: False for k in config.RELAY_PINS}
        self.setpoints = dict(config.DEFAULT_SETPOINTS)


state = SharedState()


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            temperature_c REAL, humidity_pct REAL, light_lux REAL,
            soil_zone1 REAL, soil_zone2 REAL, soil_zone3 REAL,
            heater INTEGER, fan INTEGER, humidifier INTEGER, grow_lights INTEGER
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS setpoints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL, metric TEXT NOT NULL, value REAL NOT NULL,
            applied INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


def sensor_reader_loop():
    dht_sensors = {}
    if HARDWARE_AVAILABLE:
        for zone, pin in config.DHT_PINS.items():
            dht_sensors[zone] = adafruit_dht.DHT22(getattr(board, f"D{pin}"))

        i2c = busio.I2C(board.SCL, board.SDA)
        light_sensor = adafruit_bh1750.BH1750(i2c)

        spi = busio.SPI(clock=board.SCK, MISO=board.MISO, MOSI=board.MOSI)
        cs = digitalio.DigitalInOut(board.CE0)
        mcp = MCP3008(spi, cs)
        soil_channels = {
            zone: AnalogIn(mcp, ch) for zone, ch in config.SOIL_ADC_CHANNELS.items()
        }

    while True:
        if HARDWARE_AVAILABLE:
            try:
                temps, humids = [], []
                for sensor in dht_sensors.values():
                    temps.append(sensor.temperature)
                    humids.append(sensor.humidity)
                with state.lock:
                    state.temperature_c = sum(temps) / len(temps)
                    state.humidity_pct = sum(humids) / len(humids)
                    state.light_lux = light_sensor.lux
                    for zone, ch in soil_channels.items():
                        state.soil_moisture_pct[zone] = round((ch.voltage / 3.3) * 100, 1)
            except RuntimeError as e:
                print(f"Sensor read error (expected occasionally with DHT22): {e}")
        time.sleep(2)


def apply_pending_setpoints():
    conn = sqlite3.connect(config.DB_PATH)
    rows = conn.execute("SELECT id, metric, value FROM setpoints WHERE applied=0").fetchall()
    for row_id, metric, value in rows:
        with state.lock:
            state.setpoints[metric] = value
        conn.execute("UPDATE setpoints SET applied=1 WHERE id=?", (row_id,))
        print(f"Applied remote setpoint override: {metric} = {value}")
    conn.commit()
    conn.close()


def log_cycle():
    with state.lock:
        conn = sqlite3.connect(config.DB_PATH)
        conn.execute(
            "INSERT INTO log (ts, temperature_c, humidity_pct, light_lux, "
            "soil_zone1, soil_zone2, soil_zone3, heater, fan, humidifier, grow_lights) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                datetime.now().isoformat(), state.temperature_c, state.humidity_pct,
                state.light_lux,
                state.soil_moisture_pct["zone1"], state.soil_moisture_pct["zone2"],
                state.soil_moisture_pct["zone3"],
                int(state.relay_state["heater"]), int(state.relay_state["fan"]),
                int(state.relay_state["humidifier"]), int(state.relay_state["grow_lights"]),
            ),
        )
        conn.commit()
        conn.close()


def set_relay(name: str, on: bool):
    state.relay_state[name] = on
    if HARDWARE_AVAILABLE:
        GPIO.output(config.RELAY_PINS[name], GPIO.HIGH if on else GPIO.LOW)
        GPIO.output(config.STATUS_LED_PINS[name], GPIO.HIGH if on else GPIO.LOW)


def control_cycle(temp_pid: PID):
    apply_pending_setpoints()
    with state.lock:
        temp = state.temperature_c
        humidity = state.humidity_pct
        light_lux = state.light_lux
        sp = dict(state.setpoints)

    # Temperature: PID output (0-1 duty) -> heater on if duty > 0.5, fan on if too hot
    duty = temp_pid.update(sp["temperature_c"], temp)
    set_relay("heater", duty > 0.5 and temp < sp["temperature_c"])
    set_relay("fan", temp > sp["temperature_c"] + 1.5)

    # Humidity: simple hysteresis band
    set_relay("humidifier", humidity < sp["humidity_pct"] - 5)

    # Grow lights: on during daylight hours if ambient light is low
    hour = datetime.now().hour
    in_schedule = config.GROW_LIGHT_HOURS[0] <= hour < config.GROW_LIGHT_HOURS[1]
    set_relay("grow_lights", in_schedule and light_lux < config.LOW_LIGHT_LUX_THRESHOLD)

    log_cycle()
    print(
        f"T={temp:.1f}C H={humidity:.0f}% Lux={light_lux:.0f} | "
        f"heater={state.relay_state['heater']} fan={state.relay_state['fan']} "
        f"humidifier={state.relay_state['humidifier']} lights={state.relay_state['grow_lights']}"
    )


def main():
    init_db()
    if HARDWARE_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        for pin in list(config.RELAY_PINS.values()) + list(config.STATUS_LED_PINS.values()):
            GPIO.setup(pin, GPIO.OUT, initial=GPIO.LOW)

    threading.Thread(target=sensor_reader_loop, daemon=True).start()
    temp_pid = PID(config.PID_KP, config.PID_KI, config.PID_KD)

    print("Greenhouse control loop running. Ctrl+C to stop.")
    try:
        while True:
            control_cycle(temp_pid)
            time.sleep(config.CONTROL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        if HARDWARE_AVAILABLE:
            GPIO.cleanup()


if __name__ == "__main__":
    main()
