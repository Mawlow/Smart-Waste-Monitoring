/*
 * Smart Waste Monitoring - ESP32 (Arduino IDE)
 * 
 * Reads AJ-SR04M ultrasonic sensor and serves data over HTTP.
 * Flask server polls this device using the ESP32 IP shown on Serial Monitor.
 * 
 * Board: ESP32 Dev Module
 * Upload Speed: 115200
 * 
 * How to use:
 *   1. Open Arduino IDE, paste this code
 *   2. Install ESP32 board package (Tools > Board > Boards Manager > search "esp32")
 *   3. Select board: Tools > Board > ESP32 Dev Module
 *   4. Edit WiFi credentials and sensor calibration below
 *   5. Upload, open Serial Monitor (115200 baud)
 *   6. Note the ESP32 IP shown, enter it in the dashboard "Add bin" form
 *
 * Wiring (AJ-SR04M):
 *   TRIG  -> GPIO 5
 *   ECHO  -> GPIO 18
 *   VCC   -> 5V
 *   GND   -> GND
 */

#include <WiFi.h>
#include <WebServer.h>

// ==================== CONFIGURATION ====================

// WiFi credentials
const char* WIFI_SSID     = "ZTE_2.4G_2hDpYx";
const char* WIFI_PASSWORD = "dniZYDVK";

// Sensor pins (AJ-SR04M)
const int PIN_TRIG = 5;
const int PIN_ECHO = 18;

// Calibration: distance in cm
const float DIST_CM_EMPTY = 80.0;  // sensor-to-bottom when bin is empty
const float DIST_CM_FULL  = 5.0;   // sensor-to-trash when bin is full
const float MIN_VALID_CM  = 2.0;   // below this = no echo / invalid

// Timing
const unsigned long SENSOR_INTERVAL_MS = 5000;  // read sensor every 5s

// ==================== GLOBALS ====================

WebServer server(80);

int    currentFill   = 0;
String currentStatus = "empty";
float  currentDist   = 0.0;

unsigned long lastSensorRead = 0;

// ==================== SENSOR ====================

float readDistanceCm() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  long duration = pulseIn(PIN_ECHO, HIGH, 30000);  // timeout 30ms
  if (duration == 0) {
    return 0.0;
  }
  return duration * 0.0343 / 2.0;
}

int distanceToFillLevel(float distCm) {
  // Returns -1 if invalid (no echo / too close)
  if (distCm < MIN_VALID_CM) {
    return -1;
  }
  float span = DIST_CM_EMPTY - DIST_CM_FULL;
  if (span <= 0) return 50;

  float fill = 100.0 - 100.0 * (distCm - DIST_CM_FULL) / span;
  if (fill < 0)   fill = 0;
  if (fill > 100)  fill = 100;
  return (int)(fill + 0.5);
}

String fillLevelToStatus(int fillLevel) {
  if (fillLevel >= 67) return "full";
  if (fillLevel >= 34) return "half";
  return "empty";
}

// ==================== HTTP HANDLER ====================

void handleStatus() {
  String json = "{";
  json += "\"fill_level\":" + String(currentFill) + ",";
  json += "\"status\":\"" + currentStatus + "\",";
  json += "\"distance_cm\":" + String(currentDist, 1);
  json += "}";

  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.send(200, "application/json", json);
}

void handleNotFound() {
  // Any path returns status (Flask hits /status)
  handleStatus();
}

// ==================== WIFI ====================

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;

  Serial.printf("[WiFi] Connecting to %s ", WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("[WiFi] Connected! ESP32 IP: %s\n", WiFi.localIP().toString().c_str());
  } else {
    Serial.println("[WiFi] Failed to connect");
  }
}

// ==================== SETUP & LOOP ====================

void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  digitalWrite(PIN_TRIG, LOW);

  Serial.println();
  Serial.println("Smart Waste Monitoring - Arduino IDE (C++)");

  connectWiFi();

  server.on("/status", handleStatus);
  server.onNotFound(handleNotFound);
  server.begin();

  Serial.println();
  Serial.println("==================================================");
  Serial.printf("  ESP32 IP: %s\n", WiFi.localIP().toString().c_str());
  Serial.println("  Enter this IP in the dashboard 'Add bin' form");
  Serial.printf("  Server: http://%s/status\n", WiFi.localIP().toString().c_str());
  Serial.println("==================================================");
  Serial.println();
}

void loop() {
  // WiFi reconnect
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
    if (WiFi.status() != WL_CONNECTED) {
      delay(5000);
      return;
    }
  }

  // Handle HTTP requests
  server.handleClient();

  // Read sensor periodically
  unsigned long now = millis();
  if (now - lastSensorRead >= SENSOR_INTERVAL_MS) {
    lastSensorRead = now;

    float distCm = readDistanceCm();
    currentDist = distCm;

    int fill = distanceToFillLevel(distCm);
    if (fill >= 0) {
      currentFill = fill;
      currentStatus = fillLevelToStatus(currentFill);
      Serial.printf("[Sensor] %.1f cm -> %d%% (%s)\n", distCm, currentFill, currentStatus.c_str());
    } else {
      Serial.printf("[Sensor] %.1f cm -> no echo (keeping: %d%%)\n", distCm, currentFill);
    }
  }

  delay(10);
}
