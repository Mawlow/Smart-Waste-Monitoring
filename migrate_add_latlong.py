"""One-time migration: add latitude and longitude columns to trash_bins."""
import sqlite3
from pathlib import Path

# Same path as config.py
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "instance" / "waste_monitor.db"

if not DB_PATH.exists():
    print("Database not found at", DB_PATH)
    exit(1)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

for col in ("latitude", "longitude"):
    try:
        cur.execute(f"ALTER TABLE trash_bins ADD COLUMN {col} REAL")
        conn.commit()
        print(f"Added column: {col}")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print(f"Column {col} already exists, skipping")
        else:
            raise
conn.close()
print("Done.")
