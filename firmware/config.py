# Smart Waste Monitoring - MicroPython config
# Edit these for your WiFi and sensor calibration.
# No server IP needed — Flask polls the ESP32 using the IP shown at boot.

# ----- WiFi -----
WIFI_SSID = "ZTE_2.4G_2hDpYx"
WIFI_PASSWORD = "dniZYDVK"

# ----- Sensor (AJ-SR04M: TRIG=GPIO5, ECHO=GPIO18) -----
SENSOR_PIN_TRIG = 5
SENSOR_PIN_ECHO = 18

# Distance in cm: empty bin = far, full bin = near
DIST_CM_EMPTY = 80  # cm when bin is empty (sensor to bottom)
DIST_CM_FULL = 5    # cm when bin is full (sensor to trash surface)

# ----- Timing -----
INTERVAL_READ_MS = 5000   # Read sensor every 5 s
WIFI_RETRY_MS = 5000      # Retry WiFi every 5 s if disconnected
