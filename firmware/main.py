"""
Smart Waste Monitoring - MicroPython (ESP32)
Reads AJ-SR04M ultrasonic sensor and serves data over HTTP.
Flask server polls this device using the ESP32 IP entered in the dashboard.
No server IP needed — just connect to WiFi, note the IP, add it in the dashboard.
Run from Thonny: open main.py, then Run current script (F5).
"""

import time
import machine
import network
import socket
import json
import config

# Pins
trig = machine.Pin(config.SENSOR_PIN_TRIG, machine.Pin.OUT)
echo = machine.Pin(config.SENSOR_PIN_ECHO, machine.Pin.IN)
trig.off()

# Current state (updated by sensor loop, read by HTTP handler)
current_fill = 0
current_status = "empty"
current_dist = 0.0

MIN_VALID_CM = 2.0


def ultrasonic_read_cm():
    """Measure distance in cm. Returns 0 on timeout/error."""
    trig.off()
    time.sleep_us(2)
    trig.on()
    time.sleep_us(10)
    trig.off()
    try:
        us = machine.time_pulse_us(echo, 1, 30000)
        if us < 0:
            return 0.0
        return us * 0.0343 / 2.0
    except OSError:
        return 0.0


def distance_to_fill_level(dist_cm):
    """Convert distance (cm) to fill level 0-100. Returns None if invalid."""
    if dist_cm is None or dist_cm < MIN_VALID_CM:
        return None
    span = config.DIST_CM_EMPTY - config.DIST_CM_FULL
    if span <= 0:
        return 50
    fill = 100.0 - 100.0 * (dist_cm - config.DIST_CM_FULL) / span
    if fill < 0:
        fill = 0
    if fill > 100:
        fill = 100
    return int(round(fill))


def fill_level_to_status(fill_level):
    """Fill level 0-100 -> status string."""
    if fill_level >= 67:
        return "full"
    if fill_level >= 34:
        return "half"
    return "empty"


def wifi_connect():
    """Connect to WiFi. Waits up to 10s for connection."""
    wlan = network.WLAN(network.STA_IF)
    if wlan.isconnected():
        print("[WiFi] Already connected | IP: %s" % wlan.ifconfig()[0])
        return wlan
    wlan.active(True)
    wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
    print("[WiFi] Connecting to %s ..." % config.WIFI_SSID)
    for _ in range(20):
        if wlan.isconnected():
            break
        time.sleep_ms(500)
    if wlan.isconnected():
        print("[WiFi] Connected! ESP32 IP: %s" % wlan.ifconfig()[0])
    else:
        print("[WiFi] Failed to connect")
    return wlan


def start_http_server():
    """Start a non-blocking TCP server on port 80."""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", 80))
    srv.listen(2)
    srv.setblocking(False)
    return srv


def handle_http(srv):
    """Check for an incoming HTTP request and respond with sensor JSON. Non-blocking."""
    try:
        conn, addr = srv.accept()
    except OSError:
        return
    try:
        conn.settimeout(2)
        conn.recv(512)
        body = json.dumps({
            "fill_level": current_fill,
            "status": current_status,
            "distance_cm": round(current_dist, 1),
        })
        resp = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: application/json\r\n"
            "Access-Control-Allow-Origin: *\r\n"
            "Connection: close\r\n"
            "Content-Length: %d\r\n"
            "\r\n%s"
        ) % (len(body), body)
        conn.send(resp.encode())
    except Exception as e:
        print("[HTTP] Error:", e)
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main():
    global current_fill, current_status, current_dist

    print("\nSmart Waste Monitoring - MicroPython")
    wlan = wifi_connect()

    srv = start_http_server()
    ip = wlan.ifconfig()[0] if wlan.isconnected() else "0.0.0.0"
    print("")
    print("=" * 50)
    print("  ESP32 IP: %s" % ip)
    print("  Enter this IP in the dashboard 'Add bin' form")
    print("  Server: http://%s/status" % ip)
    print("=" * 50)
    print("")

    last_read_ms = 0

    while True:
        now_ms = time.ticks_ms()

        # WiFi reconnect
        wlan = network.WLAN(network.STA_IF)
        if not wlan.isconnected():
            if time.ticks_diff(now_ms, last_read_ms) >= config.WIFI_RETRY_MS:
                last_read_ms = now_ms
                wifi_connect()
            time.sleep_ms(100)
            continue

        # Read sensor periodically
        if time.ticks_diff(now_ms, last_read_ms) >= config.INTERVAL_READ_MS:
            last_read_ms = now_ms
            dist_cm = ultrasonic_read_cm()
            current_dist = dist_cm
            fill = distance_to_fill_level(dist_cm)
            if fill is not None:
                current_fill = fill
                current_status = fill_level_to_status(current_fill)
                print("[Sensor] %.1f cm -> %d%% (%s)" % (dist_cm, current_fill, current_status))
            else:
                print("[Sensor] %.1f cm -> no echo (keeping: %d%%)" % (dist_cm or 0.0, current_fill))

        # Handle incoming HTTP requests (non-blocking)
        handle_http(srv)

        time.sleep_ms(50)


if __name__ == "__main__":
    main()
