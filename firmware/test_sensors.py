# test_sensors.py - Console-only test for AJ-SR04M ultrasonic (Smart Waste bin fill level)
# Run in Thonny; same pins as main: TRIG=5, ECHO=18
# When fill level reaches "full" (red), prints "BIN FULL!"

import time
import machine

# Same pins as main project (config.py)
SENSOR_PIN_TRIG = 5   # AJ-SR04M TRIG -> GPIO 5
SENSOR_PIN_ECHO = 18  # AJ-SR04M ECHO -> GPIO 18

# Calibration (same as config.py; empty bin = far, full bin = near)
DIST_CM_EMPTY = 80  # cm when bin is empty (sensor to bottom)
DIST_CM_FULL = 5    # cm when bin is full (sensor to trash surface)

# Optional: use config if available (so one place to edit)
try:
    import config
    SENSOR_PIN_TRIG = getattr(config, "SENSOR_PIN_TRIG", SENSOR_PIN_TRIG)
    SENSOR_PIN_ECHO = getattr(config, "SENSOR_PIN_ECHO", SENSOR_PIN_ECHO)
    DIST_CM_EMPTY = getattr(config, "DIST_CM_EMPTY", DIST_CM_EMPTY)
    DIST_CM_FULL = getattr(config, "DIST_CM_FULL", DIST_CM_FULL)
except ImportError:
    pass

# Status thresholds (same as main.py): empty 0-33%, half 34-66%, full 67-100%
FULL_THRESHOLD_PCT = 67

# 0.0 cm = no echo (timeout). AJ-SR04M min range ~2-3 cm. Below this = invalid, don't treat as "full".
MIN_VALID_CM = 2.0


def ultrasonic_read_cm(trig_pin, echo_pin):
    """Measure distance in cm. Returns 0 on timeout/error."""
    trig_pin.off()
    time.sleep_us(2)
    trig_pin.on()
    time.sleep_us(10)
    trig_pin.off()
    try:
        us = machine.time_pulse_us(echo_pin, 1, 30000)  # wait for HIGH, timeout 30ms
        if us < 0:
            return 0.0
        return us * 0.0343 / 2.0  # cm (speed of sound)
    except OSError:
        return 0.0


def is_valid_reading(dist_cm):
    """False if no echo (0) or below sensor min range (too close)."""
    return dist_cm is not None and dist_cm >= MIN_VALID_CM


def distance_to_fill_level(dist_cm):
    """Convert distance (cm) to fill level 0-100. Use only when is_valid_reading(dist_cm)."""
    if dist_cm is None or dist_cm < MIN_VALID_CM:
        return None  # invalid: no echo or too close
    span = DIST_CM_EMPTY - DIST_CM_FULL
    if span <= 0:
        return 50
    fill = 100.0 - 100.0 * (dist_cm - DIST_CM_FULL) / span
    if fill < 0:
        fill = 0
    if fill > 100:
        fill = 100
    return int(round(fill))


def fill_level_to_status(fill_level):
    """Fill level 0-100 -> status (empty / half / full)."""
    if fill_level >= FULL_THRESHOLD_PCT:
        return "full"
    if fill_level >= 34:
        return "half"
    return "empty"


def main():
    print("Smart Waste Monitoring - Sensor test (console only)")
    print("Pins: AJ-SR04M TRIG=%d  ECHO=%d" % (SENSOR_PIN_TRIG, SENSOR_PIN_ECHO))
    print("Calibration: empty=%d cm  full=%d cm" % (DIST_CM_EMPTY, DIST_CM_FULL))
    print("-" * 50)

    trig = None
    echo = None
    try:
        trig = machine.Pin(SENSOR_PIN_TRIG, machine.Pin.OUT)
        echo = machine.Pin(SENSOR_PIN_ECHO, machine.Pin.IN)
        trig.off()
        print("AJ-SR04M OK (TRIG=%d, ECHO=%d)" % (SENSOR_PIN_TRIG, SENSOR_PIN_ECHO))
    except Exception as e:
        print("AJ-SR04M init failed:", e)

    print("Status: empty (green) 0-33%% | half (orange) 34-66%% | full (red) >=%d%%" % FULL_THRESHOLD_PCT)
    print("Note: 0.0 cm = no echo (timeout or bad wiring) -> shown as INVALID, not full.")
    print("-" * 50)
    print("Reading... (Ctrl+C to stop)\n")

    while True:
        if trig is None or echo is None:
            print("Sensor not available")
            time.sleep(2)
            continue

        try:
            dist_cm = ultrasonic_read_cm(trig, echo)
            if not is_valid_reading(dist_cm):
                print("AJ-SR04M | Distance: %.1f cm  INVALID (no echo / too close) - check wiring & min range ~2 cm" % (dist_cm or 0.0))
                print("         -> 0.0 cm usually means: timeout, loose ECHO wire, or object < 2 cm away.")
            else:
                fill_level = distance_to_fill_level(dist_cm)
                status = fill_level_to_status(fill_level)
                print("AJ-SR04M | Distance: %.1f cm  Fill: %d%%  Status: %s" % (dist_cm, fill_level, status))
                if status == "full":
                    print("")
                    print(">>> BIN FULL! <<<")
                    print("    Fill=%d%%  Distance=%.1f cm" % (fill_level, dist_cm))
                    print("")

        except Exception as e:
            print("AJ-SR04M read error:", e)

        print("-" * 50)
        time.sleep(2)


if __name__ == "__main__":
    main()
