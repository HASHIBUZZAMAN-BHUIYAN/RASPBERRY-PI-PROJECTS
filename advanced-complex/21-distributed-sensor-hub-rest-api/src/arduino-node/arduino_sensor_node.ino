/*
 * Distributed Sensor Hub — Arduino Uno sensor node.
 *
 * The Arduino Uno has no native networking, so instead of talking HTTP
 * itself, it reads an LM35 analog temperature sensor and writes a simple
 * CSV line over USB-serial every few seconds:
 *
 *     node_id,sensor_type,value,unit\n
 *
 * The Pi hub's serial_bridge.py (src/pi-hub/serial_bridge.py) reads this
 * stream continuously and forwards each line into the same REST API the
 * ESP32 node posts to directly, authenticating as this node using its own
 * bearer token. This is the documented "relay through USB-serial to an
 * always-on bridge script" alternative for boards without networking.
 *
 * No libraries beyond the Arduino core are required.
 */

const char* NODE_ID = "arduino_node_1";   // must match ARDUINO_NODE_TOKEN's owner in the hub's .env
const int LM35_PIN = A0;
const unsigned long PUBLISH_INTERVAL_MS = 5000;

float readTemperatureC() {
  int raw = analogRead(LM35_PIN);
  float millivolts = raw * (5000.0 / 1024.0);
  return millivolts / 10.0;   // LM35: 10mV per degree C
}

void setup() {
  Serial.begin(9600);
}

void loop() {
  float tempC = readTemperatureC();

  Serial.print(NODE_ID);
  Serial.print(",temperature,");
  Serial.print(tempC, 2);
  Serial.println(",C");

  delay(PUBLISH_INTERVAL_MS);
}
