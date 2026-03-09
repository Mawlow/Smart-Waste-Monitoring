"""Database models."""
from datetime import datetime
from flask_login import UserMixin
from app import db


class User(UserMixin, db.Model):
    """User model for authentication."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<User {self.username}>"


class TrashBin(db.Model):
    """Trash bin linked to an ESP32 device."""
    __tablename__ = "trash_bins"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200), nullable=False)
    esp32_ip = db.Column(db.String(45), nullable=False, unique=True)  # IPv6 max length
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    readings = db.relationship("BinReading", backref="bin", lazy="dynamic", cascade="all, delete-orphan", order_by="BinReading.recorded_at.desc()")

    def latest_reading(self):
        """Get the most recent reading for this bin."""
        return self.readings.first()

    def __repr__(self):
        return f"<TrashBin {self.name} @ {self.location}>"


class BinReading(db.Model):
    """Single waste level reading from a trash bin (ESP32)."""
    __tablename__ = "bin_readings"

    id = db.Column(db.Integer, primary_key=True)
    bin_id = db.Column(db.Integer, db.ForeignKey("trash_bins.id"), nullable=False)
    fill_level = db.Column(db.Integer, nullable=False)  # 0-100 percentage
    status = db.Column(db.String(20), nullable=False)  # empty, half, full
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<BinReading bin_id={self.bin_id} level={self.fill_level}% at {self.recorded_at}>"
