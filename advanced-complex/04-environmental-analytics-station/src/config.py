"""Shared configuration for the environmental analytics station."""

DB_PATH = "src/env.db"
POLL_INTERVAL_SECONDS = 10
ALERT_CHECK_INTERVAL_SECONDS = 30

MUX_CHANNELS = {
    "co2_ppm": 0,
    "voc_index": 1,
    "bme280": 2,
    "uv_index": 3,
}

ALERT_LED_PIN = 27
PM_UART_PORT = "/dev/serial0"
PM_UART_BAUD = 9600

NOISE_ADC_CHANNEL = 0

THRESHOLDS = {
    "co2_ppm": 1500,
    "voc_index": 300,
    "pm25_ugm3": 35,
    "noise_db": 85,
}
