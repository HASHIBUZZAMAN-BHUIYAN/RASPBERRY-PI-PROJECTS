"""
Environmental Analytics Station — multi-sensor polling + storage engine.

Polls I2C sensors behind a TCA9548A mux, a UART particulate sensor, and an
SPI noise ADC concurrently, writing every reading to SQLite. Run alongside
dashboard_app.py (separate process) for the web UI.
"""
import sqlite3
import threading
import time
from datetime import datetime

import board
import busio
import serial

import config

db_lock = threading.Lock()


def init_db():
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            threshold REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def store_reading(metric: str, value: float):
    with db_lock:
        conn = sqlite3.connect(config.DB_PATH)
        conn.execute(
            "INSERT INTO readings (ts, metric, value) VALUES (?, ?, ?)",
            (datetime.now().isoformat(), metric, value),
        )
        conn.commit()
        conn.close()


def i2c_mux_poll_loop():
    """Round-robins the TCA9548A channels reading each I2C sensor in turn."""
    i2c = busio.I2C(board.SCL, board.SDA)
    # Sensor driver objects are created lazily per read using the mux's
    # per-channel I2C proxy (see adafruit_tca9548a docs) — abbreviated here
    # for clarity; each real sensor library call replaces the stub below.
    import adafruit_tca9548a
    mux = adafruit_tca9548a.TCA9548A(i2c)

    while True:
        try:
            # CH0 - SCD41 CO2
            co2 = read_scd41(mux[config.MUX_CHANNELS["co2_ppm"]])
            store_reading("co2_ppm", co2)

            # CH1 - SGP40 VOC index
            voc = read_sgp40(mux[config.MUX_CHANNELS["voc_index"]])
            store_reading("voc_index", voc)

            # CH2 - BME280 temp/humidity/pressure
            temp, humidity, pressure = read_bme280(mux[config.MUX_CHANNELS["bme280"]])
            store_reading("temperature_c", temp)
            store_reading("humidity_pct", humidity)
            store_reading("pressure_hpa", pressure)

            # CH3 - VEML6075 UV index
            uv = read_veml6075(mux[config.MUX_CHANNELS["uv_index"]])
            store_reading("uv_index", uv)
        except OSError as e:
            print(f"I2C read error: {e}")
        time.sleep(config.POLL_INTERVAL_SECONDS)


def read_scd41(i2c_channel) -> float:
    import adafruit_scd4x
    sensor = adafruit_scd4x.SCD4X(i2c_channel)
    sensor.start_periodic_measurement()
    while not sensor.data_ready:
        time.sleep(0.2)
    return float(sensor.CO2)


def read_sgp40(i2c_channel) -> float:
    import adafruit_sgp40
    sensor = adafruit_sgp40.SGP40(i2c_channel)
    return float(sensor.raw)


def read_bme280(i2c_channel):
    import adafruit_bme280.basic as adafruit_bme280
    sensor = adafruit_bme280.Adafruit_BME280_I2C(i2c_channel)
    return sensor.temperature, sensor.relative_humidity, sensor.pressure


def read_veml6075(i2c_channel) -> float:
    import adafruit_veml6075
    sensor = adafruit_veml6075.VEML6075(i2c_channel)
    return float(sensor.uv_index)


def pm_uart_loop():
    """Reads PMS5003 particulate sensor frames continuously over UART."""
    ser = serial.Serial(config.PM_UART_PORT, config.PM_UART_BAUD, timeout=2)
    while True:
        frame = ser.read(32)
        if len(frame) == 32 and frame[0] == 0x42 and frame[1] == 0x4D:
            pm25 = (frame[12] << 8) | frame[13]
            pm10 = (frame[14] << 8) | frame[15]
            store_reading("pm25_ugm3", float(pm25))
            store_reading("pm10_ugm3", float(pm10))
        time.sleep(1)


def noise_spi_loop():
    """Samples the MCP3008 ADC for the analog noise sensor."""
    import busio
    import digitalio
    from adafruit_mcp3xxx.mcp3008 import MCP3008
    from adafruit_mcp3xxx.analog_in import AnalogIn as MCPAnalogIn

    spi = busio.SPI(clock=board.SCK, MISO=board.MISO, MOSI=board.MOSI)
    cs = digitalio.DigitalInOut(board.CE0)
    mcp = MCP3008(spi, cs)
    channel = MCPAnalogIn(mcp, config.NOISE_ADC_CHANNEL)

    while True:
        # crude dB estimate from raw voltage swing; calibrate per mic module
        db_estimate = 30 + (channel.voltage / 3.3) * 70
        store_reading("noise_db", round(db_estimate, 1))
        time.sleep(config.POLL_INTERVAL_SECONDS)


def alert_checker_loop():
    import RPi.GPIO as GPIO
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(config.ALERT_LED_PIN, GPIO.OUT, initial=GPIO.LOW)

    while True:
        with db_lock:
            conn = sqlite3.connect(config.DB_PATH)
            any_breach = False
            for metric, threshold in config.THRESHOLDS.items():
                row = conn.execute(
                    "SELECT value FROM readings WHERE metric=? ORDER BY ts DESC LIMIT 1",
                    (metric,),
                ).fetchone()
                if row and row[0] > threshold:
                    any_breach = True
                    conn.execute(
                        "INSERT INTO alerts (ts, metric, value, threshold) VALUES (?, ?, ?, ?)",
                        (datetime.now().isoformat(), metric, row[0], threshold),
                    )
            conn.commit()
            conn.close()
        GPIO.output(config.ALERT_LED_PIN, GPIO.HIGH if any_breach else GPIO.LOW)
        time.sleep(config.ALERT_CHECK_INTERVAL_SECONDS)


def main():
    init_db()
    threads = [
        threading.Thread(target=i2c_mux_poll_loop, daemon=True),
        threading.Thread(target=pm_uart_loop, daemon=True),
        threading.Thread(target=noise_spi_loop, daemon=True),
        threading.Thread(target=alert_checker_loop, daemon=True),
    ]
    for t in threads:
        t.start()

    print("Environmental station running. Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
