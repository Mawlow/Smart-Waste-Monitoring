/**
 * Smart Waste Monitoring - ESP32 Firmware Config
 * Subsystem: configuration (shared by WiFi, sensor, HTTP)
 */

#ifndef CONFIG_H
#define CONFIG_H

// ----- WiFi subsystem -----
#define WIFI_SSID       "YOUR_WIFI_SSID"
#define WIFI_PASSWORD   "YOUR_WIFI_PASSWORD"

// ----- Server (Flask backend) -----
#define SERVER_HOST     "192.168.1.100"   // Your Flask server IP
#define SERVER_PORT     5000
#define SERVER_URL      "http://" SERVER_HOST ":" STR(SERVER_PORT)
#define STR(x)          #x

// This device's bin_id (register same bin in Flask admin with this ESP32's IP)
#define BIN_ID          1

// ----- Sensor subsystem -----
#define SENSOR_PIN_TRIG 5   // Ultrasonic TRIG (or N/A for mock)
#define SENSOR_PIN_ECHO 18  // Ultrasonic ECHO (or N/A for mock)
#define USE_MOCK_SENSOR 1   // 1 = mock fill level for debugging, 0 = real sensor

// ----- Main loop timing -----
#define INTERVAL_READ_MS    5000   // Read sensor every 5s
#define INTERVAL_SEND_MS     10000  // Send to server every 10s
#define WIFI_RETRY_MS       5000   // Retry WiFi every 5s if disconnected

// ----- Debug (communication between subsystems) -----
#define DEBUG_SERIAL        1       // 1 = log to Serial for debugging
#define DEBUG_SENSOR        1
#define DEBUG_HTTP          1

#endif
