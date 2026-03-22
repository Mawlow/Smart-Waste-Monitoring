"""Application configuration."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-change-in-production"
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'instance' / 'waste_monitor.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_BINS = 10  # Maximum number of trash bins
    ESP32_REQUEST_TIMEOUT = 3  # seconds
    ESP32_POLL_INTERVAL = 10  # seconds between polling each ESP32
