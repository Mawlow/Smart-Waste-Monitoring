# Smart Waste Monitoring

Web app for monitoring garbage bin fill levels. Built with **Flask**; supports up to 10 bins and optional ESP32 sensor integration.

---

## How to set up and run

### 1. Prerequisites

- **Python 3.8+** installed on your machine  
- A terminal (PowerShell, CMD, or Bash)

### 2. Open the project folder

```bash
cd "d:\Smart trashbin"
```

*(Use your actual path to the project if different.)*

### 3. Create a virtual environment

**Windows (PowerShell or CMD):**

```bash
python -m venv venv
venv\Scripts\activate
```

You should see `(venv)` in the prompt.

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. (Optional) Environment variables

- **`SECRET_KEY`** – Set for production (e.g. a long random string). If unset, the app uses a default dev key.
- **`DATABASE_URL`** – Default is SQLite at `instance/waste_monitor.db`. Override to use another DB (e.g. PostgreSQL).
- **`PORT`** – Default is `5000`. Set to run on another port.

Example (Windows PowerShell):

```powershell
$env:SECRET_KEY = "your-secret-key-here"
$env:PORT = "5000"
```

### 6. Run the application

```bash
python run.py
```

You should see something like:

```
 * Running on http://0.0.0.0:5000
 * Debug mode: on
```

### 7. Open in a browser

Go to:

**http://127.0.0.1:5000**

(or **http://localhost:5000**)

- Register a user, then log in.
- Add bins from **Bins → + Add bin** (up to 10 bins).
- Use the **Dashboard** for fill-level charts and map (set latitude/longitude on bins to see pins).

---

## Existing database (latitude/longitude)

If you have an older database that was created before the `latitude`/`longitude` columns existed, run once:

**Option A – migration script (if present):**

```bash
python migrate_add_latlong.py
```

**Option B – SQLite directly:**

```bash
sqlite3 instance/waste_monitor.db "ALTER TABLE trash_bins ADD COLUMN latitude REAL; ALTER TABLE trash_bins ADD COLUMN longitude REAL;"
```

*(On Windows without `sqlite3` in PATH, use a SQLite GUI or run the Python migration script.)*

---

## Quick reference

| Task              | Command / URL                          |
|-------------------|----------------------------------------|
| Run the app       | `python run.py`                        |
| Open app          | http://127.0.0.1:5000                  |
| Stop the server   | `Ctrl+C` in the terminal               |
| Default port      | 5000 (override with `PORT` env var)   |
| Database file     | `instance/waste_monitor.db` (SQLite)   |

---

## ESP32 integration

- **Server pulls from device:** App can request `http://<ESP32_IP>/status` and expect JSON:  
  `{"fill_level": 0-100, "status": "empty"|"half"|"full"}`  
  Used when you click “Refresh from ESP32” on a bin.

- **Device pushes to server (no login):**
  - `POST /api/bins/<bin_id>/reading`  
  - or `POST /api/bins/by-ip/<esp32_ip>/reading`  
  Body: `{"fill_level": 75, "status": "half"}` (status optional).

---

## Project structure

```
Smart trashbin/
├── app/
│   ├── __init__.py      # App factory, DB, login, notification context
│   ├── models.py        # User, TrashBin, BinReading
│   ├── forms.py         # Login, Register, TrashBin forms
│   ├── routes/          # auth, main, bins, api
│   ├── services/        # esp32_client (fetch from device)
│   └── templates/       # Jinja2 + Tailwind + Chart.js + Leaflet
├── config.py            # Config, MAX_BINS (10), timeouts
├── run.py               # Entry point: python run.py
├── requirements.txt
├── migrate_add_latlong.py   # One-off add lat/long columns (if needed)
└── README.md
```

## Tech stack

- **Backend:** Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF  
- **Database:** SQLite (default; configurable via `DATABASE_URL`)  
- **Frontend:** Tailwind CSS (CDN), Chart.js, Leaflet (map), vanilla JS  
