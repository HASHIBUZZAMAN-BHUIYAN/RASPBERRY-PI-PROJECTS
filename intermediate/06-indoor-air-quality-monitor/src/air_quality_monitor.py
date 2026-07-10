#!/usr/bin/env python3
"""
Indoor Air Quality Monitor
-------------------------------
Reads an MQ135 gas sensor through an MCP3008 ADC, a DHT22 for
temperature/humidity, displays everything on an SSD1306 OLED, and
buzzes an alert when air quality drops.

Wiring (BCM numbering):
    GPIO11/10/9/8 -> MCP3008 SPI (CLK/DIN/DOUT/CS), MQ135 AOUT -> MCP3008 CH0
    GPIO4         -> DHT22 DATA
    GPIO2/3       -> OLED SDA/SCL (I2C)
    GPIO18        -> Buzzer
"""
import time

import adafruit_dht
import board
import busio
import digitalio
import adafruit_mcp3xxx.mcp3008 as MCP
from adafruit_mcp3xxx.analog_in import AnalogIn
import adafruit_ssd1306
from PIL import Image, ImageDraw, ImageFont
from gpiozero import Buzzer

BUZZER_PIN = 18
POLL_INTERVAL = 5  # seconds
WARMUP_SECONDS = 60  # MQ135 heater element needs to stabilize

# AQI thresholds on our rough 0-100 scale (see raw_to_aqi()).
AQI_MODERATE = 40
AQI_POOR = 70

# --- SPI / MCP3008 setup ---
spi = busio.SPI(clock=board.SCK, MISO=board.MISO, MOSI=board.MOSI)
cs = digitalio.DigitalInOut(board.CE0)
mcp = MCP.MCP3008(spi, cs)
gas_channel = AnalogIn(mcp, MCP.P0)

# --- DHT22 setup ---
dht_sensor = adafruit_dht.DHT22(board.D4, use_pulseio=False)

# --- OLED setup ---
i2c = busio.I2C(board.SCL, board.SDA)
oled = adafruit_ssd1306.SSD1306_I2C(128, 64, i2c)
font = ImageFont.load_default()

buzzer = Buzzer(BUZZER_PIN)

baseline_raw = None  # captured after warmup, represents "clean air" for this room


def raw_to_aqi(raw_value, baseline):
    """Very rough relative AQI: 0 = same as clean-air baseline,
    100 = double the baseline raw ADC reading. This is not a
    calibrated scientific AQI, just a useful relative indicator."""
    if baseline == 0:
        return 0
    ratio = raw_value / baseline
    aqi = max(0, min(100, (ratio - 1.0) * 100))
    return aqi


def draw_display(temp_c, humidity, aqi):
    image = Image.new("1", (oled.width, oled.height))
    draw = ImageDraw.Draw(image)
    draw.text((0, 0), "Air Quality Monitor", font=font, fill=255)
    draw.text((0, 16), f"Temp: {temp_c:.1f} C" if temp_c is not None else "Temp: --", font=font, fill=255)
    draw.text((0, 28), f"Humidity: {humidity:.0f}%" if humidity is not None else "Humidity: --", font=font, fill=255)
    aqi_label = "GOOD" if aqi < AQI_MODERATE else "MODERATE" if aqi < AQI_POOR else "POOR"
    draw.text((0, 44), f"AQI: {aqi:.0f} ({aqi_label})", font=font, fill=255)
    oled.image(image)
    oled.show()


def main():
    global baseline_raw
    print(f"Warming up MQ135 for {WARMUP_SECONDS}s...")
    time.sleep(WARMUP_SECONDS)
    baseline_raw = gas_channel.value
    print(f"Baseline clean-air ADC reading: {baseline_raw}")

    try:
        while True:
            try:
                temp_c = dht_sensor.temperature
                humidity = dht_sensor.humidity
            except RuntimeError:
                temp_c, humidity = None, None

            raw = gas_channel.value
            aqi = raw_to_aqi(raw, baseline_raw)

            draw_display(temp_c, humidity, aqi)
            print(f"raw={raw} aqi={aqi:.0f} temp={temp_c} humidity={humidity}")

            if aqi >= AQI_POOR:
                buzzer.on()
                time.sleep(0.15)
                buzzer.off()

            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        buzzer.off()
        oled.fill(0)
        oled.show()
        dht_sensor.exit()
        print("\nAir quality monitor stopped.")


if __name__ == "__main__":
    main()
