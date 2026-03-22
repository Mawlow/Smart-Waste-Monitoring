# Smart Waste Monitoring – MicroPython (Thonny)

MicroPython firmware for the ESP32 + AJ-SR04M ultrasonic circuit. Sends bin fill level to the Flask web app. Use **Thonny IDE** to edit and run.

## Wiring

### Connection table

| From (sensor/board) | To (ESP32 / power) |
|--------------------|--------------------|
| **AJ-SR04M** TRIG  | ESP32 **GPIO 5**   |
| **AJ-SR04M** ECHO  | ESP32 **GPIO 18**  |
| **AJ-SR04M** VCC   | **5 V** (from MT3608 or USB) |
| **AJ-SR04M** GND   | **GND** (common)  |
| **ESP32** VIN / 5V | 5 V supply        |
| **ESP32** GND      | GND (common)      |

### Diagram (simplified)

```
                    ┌─────────────────┐
                    │   AJ-SR04M      │
                    │  (Ultrasonic)   │
     GPIO 5 ────────┤ TRIG            │
     GPIO 18 ───────┤ ECHO            │
     5 V ──────────┤ VCC             │
     GND ──────────┤ GND             │
                    └─────────────────┘
                            │
                            │ same GND, 5V from same supply
                            ▼
                    ┌─────────────────┐
                    │     ESP32       │
                    │  (NodeMCU etc.) │
                    │                 │
                    │  VIN/5V ← 5 V   │
                    │  GND   ← GND    │
                    │  WiFi → Flask   │
                    └─────────────────┘
```

### Power (battery option)

```
  18650 cell  →  TP4056 (charge/protect)  →  MT3608 (step-up to 5 V)  →  5 V rail
                                                                             │
                                                                             ├──→ ESP32 VIN (or 5V pin)
                                                                             └──→ AJ-SR04M VCC
```

- **USB:** You can power the ESP32 from USB; use the same 5 V (or 3.3 V if your module is 3.3 V) and GND for the sensor if within current limits, or use the MT3608 5 V rail for the sensor.
- **Common GND:** ESP32 GND and AJ-SR04M GND must be connected together.

### Sensor notes (AJ-SR04M)

- **Minimum range:** ~2–3 cm. Objects closer than that often give **no echo** (read as 0.0 cm). The firmware treats 0.0 cm and readings &lt; 2 cm as **invalid** (keeps last good value; test script shows "INVALID").
- **0.0 cm / 100% when nothing close:** Usually means **no echo** — check **ECHO** and **TRIG** wiring (loose or swapped), common GND, and 5 V. Run `test_sensors.py` to see "INVALID (no echo / too close) - check wiring & min range ~2 cm".

## Prerequisites

1. **Flash MicroPython on the ESP32**  
   - Download the latest [ESP32 MicroPython firmware](https://micropython.org/download/ESP32_GENERIC/) (e.g. `esp32-... .bin`).  
   - Use [esptool](https://docs.micropython.org/en/latest/esp32/tutorial/intro.html#deploying-the-firmware) or Thonny’s **Tools → Options → Interpreter → Install or update firmware** to flash the `.bin` to your ESP32.

2. **Thonny IDE**  
   - Install from [thonny.org](https://thonny.org/).  
   - In Thonny: **Tools → Options → Interpreter** → choose **MicroPython (ESP32)** and select the correct COM port.

## Configure before running

Edit **`config.py`** in this folder:

1. **WiFi**  
   - `WIFI_SSID`  
   - `WIFI_PASSWORD`

2. **Flask server**  
   - `SERVER_HOST` – IP of the machine running the Flask app (e.g. `192.168.1.100`)  
   - `SERVER_PORT` – usually `5000`  
   - `BIN_ID` – ID of the bin this device is for (must match the bin in the web app).

3. **Sensor**  
   - `DIST_CM_EMPTY` – distance in cm when bin is **empty** (sensor to bottom).  
   - `DIST_CM_FULL` – distance in cm when bin is **full** (sensor to trash surface).

## Run in Thonny

1. Connect the ESP32 via USB.  
2. In Thonny, open **`main.py`** from this `firmware` folder.  
3. **File → Save as…** and save to **“MicroPython device”** so `main.py` (and ideally `config.py`) are on the ESP32.  
4. Click **Run** (F5) to execute. The script will connect to WiFi, read the sensor, and POST to the Flask server.

To run automatically on boot, save `main.py` as **`boot.py`** on the device (or add a line in `boot.py` that runs `main`), and ensure `config.py` is also on the device.

## What the code does

- **Ultrasonic:** Triggers on GPIO5, measures echo on GPIO18, converts time to distance (cm), then to fill % using `DIST_CM_EMPTY` and `DIST_CM_FULL`.
- **Status:** `empty` (0–33%), `half` (34–66%), `full` (67–100%).
- **HTTP:** Every 10 s (see `INTERVAL_SEND_MS` in `config.py`), POSTs to  
  `http://<SERVER_HOST>:<PORT>/api/bins/<BIN_ID>/reading`  
  with JSON:  
  `{"fill_level": 0-100, "status": "empty"|"half"|"full"}`.

Ensure the Flask app is running and a bin with this `BIN_ID` exists in the web app.
