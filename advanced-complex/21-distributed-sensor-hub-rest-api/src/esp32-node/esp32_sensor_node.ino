/*
 * Distributed Sensor Hub — ESP32 sensor node.
 *
 * Reads a DHT22 temperature/humidity sensor and POSTs each reading
 * directly to the Pi hub's FastAPI REST endpoint over Wi-Fi, using a
 * bearer token for auth. This is the "native networking" companion
 * device for the Pi-hub-led distributed-sensor-hub-rest-api project.
 *
 * Library dependencies (Arduino IDE Library Manager):
 *   - "DHT sensor library" by Adafruit
 *   - "ArduinoJson" by Benoit Blanchon
 *
 * NEVER commit real Wi-Fi credentials or tokens — these are placeholders.
 */
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// ---- Placeholders: replace with your own values, do not commit real secrets ----
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* HUB_HOST      = "192.168.1.50";   // Pi hub's IP address
const int   HUB_PORT      = 8000;
const char* NODE_TOKEN    = "REPLACE_WITH_ESP32_NODE_TOKEN";   // must match ESP32_NODE_TOKEN in the hub's .env
const char* NODE_ID       = "esp32_node_1";
// ----------------------------------------------------------------------------

#define DHTPIN 4
#define DHTTYPE DHT22
DHT dht(DHTPIN, DHTTYPE);

const unsigned long PUBLISH_INTERVAL_MS = 30000;

void connectWiFi() {
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nConnected, IP: " + WiFi.localIP().toString());
}

void postReading(const char* sensorType, float value, const char* unit) {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }

  HTTPClient http;
  String url = "http://" + String(HUB_HOST) + ":" + String(HUB_PORT) + "/api/v1/readings";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Authorization", String("Bearer ") + NODE_TOKEN);

  StaticJsonDocument<256> doc;
  doc["node_id"] = NODE_ID;
  doc["sensor_type"] = sensorType;
  doc["value"] = value;
  doc["unit"] = unit;

  String payload;
  serializeJson(doc, payload);

  int httpCode = http.POST(payload);
  Serial.printf("POST %s -> %d\n", sensorType, httpCode);
  http.end();
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  connectWiFi();
}

void loop() {
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  if (!isnan(temperature)) {
    postReading("temperature", temperature, "C");
  }
  if (!isnan(humidity)) {
    postReading("humidity", humidity, "%");
  }

  delay(PUBLISH_INTERVAL_MS);
}
