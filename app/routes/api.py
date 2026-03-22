"""API routes for dashboard data and ESP32 integration."""
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from app import db
from app.models import TrashBin, BinReading

api_bp = Blueprint("api", __name__)


def _reading_to_dict(r):
    return {
        "fill_level": r.fill_level,
        "status": r.status,
        "recorded_at": r.recorded_at.isoformat() if r.recorded_at else None,
    }


# --- Mobile app (MIT App Inventor): alerts without login ---

@api_bp.route("/alerts")
def alerts():
    """
    Public endpoint for mobile app: list bins that are currently FULL (need emptying).
    No login required. Poll this from MIT App Inventor to show notifications.
    Returns: { "full_bins": [...], "count": N, "message": "N bin(s) need emptying" }
    """
    bins = TrashBin.query.filter_by(is_active=True).order_by(TrashBin.id).all()
    full_bins = []
    for b in bins:
        latest = b.latest_reading()
        if latest and latest.status == "full":
            full_bins.append({
                "id": b.id,
                "name": b.name,
                "location": b.location,
                "fill_level": latest.fill_level,
                "status": latest.status,
                "last_update": latest.recorded_at.isoformat() if latest.recorded_at else None,
            })
    count = len(full_bins)
    if count == 0:
        message = "No bins need emptying"
    elif count == 1:
        message = "1 bin needs emptying"
    else:
        message = f"{count} bins need emptying"
    return jsonify({
        "full_bins": full_bins,
        "count": count,
        "message": message,
    })


@api_bp.route("/bins")
@login_required
def list_bins():
    """Return all bins with latest reading for dashboard."""
    bins = TrashBin.query.filter_by(is_active=True).order_by(TrashBin.id).all()
    out = []
    for b in bins:
        latest = b.latest_reading()
        out.append({
            "id": b.id,
            "name": b.name,
            "location": b.location,
            "esp32_ip": b.esp32_ip,
            "latitude": b.latitude,
            "longitude": b.longitude,
            "fill_level": latest.fill_level if latest else None,
            "status": latest.status if latest else "unknown",
            "last_update": latest.recorded_at.isoformat() if latest and latest.recorded_at else None,
        })
    return jsonify(out)


@api_bp.route("/bins/<int:bin_id>")
@login_required
def bin_detail(bin_id):
    """Return a single bin with its latest reading."""
    bin_obj = TrashBin.query.get_or_404(bin_id)
    latest = bin_obj.latest_reading()
    return jsonify({
        "id": bin_obj.id,
        "name": bin_obj.name,
        "location": bin_obj.location,
        "esp32_ip": bin_obj.esp32_ip,
        "latitude": bin_obj.latitude,
        "longitude": bin_obj.longitude,
        "fill_level": latest.fill_level if latest else None,
        "status": latest.status if latest else "unknown",
        "last_update": latest.recorded_at.isoformat() if latest and latest.recorded_at else None,
    })


@api_bp.route("/bins/<int:bin_id>/readings")
@login_required
def bin_readings(bin_id):
    """Return historical readings for a bin (for charts)."""
    bin_obj = TrashBin.query.get_or_404(bin_id)
    limit = min(int(request.args.get("limit", 50)), 200)
    readings = bin_obj.readings.limit(limit).all()
    readings = list(reversed(readings))
    return jsonify({
        "bin_id": bin_id,
        "readings": [
            {"fill_level": r.fill_level, "status": r.status, "recorded_at": r.recorded_at.isoformat()}
            for r in readings
        ],
    })


# --- ESP32 integration: device sends data to the server ---

@api_bp.route("/bins/<int:bin_id>/reading", methods=["POST"])
def submit_reading(bin_id):
    """
    Accept a waste level reading from an ESP32 device.
    No login required so ESP32 can POST with minimal auth (e.g. token in header later).
    JSON body: { "fill_level": 0-100, "status": "empty"|"half"|"full" (optional) }
    """
    bin_obj = TrashBin.query.filter_by(id=bin_id, is_active=True).first()
    if not bin_obj:
        return jsonify({"error": "Bin not found"}), 404
    data = request.get_json(force=True, silent=True) or {}
    fill_level = data.get("fill_level")
    if fill_level is None:
        return jsonify({"error": "fill_level required"}), 400
    try:
        fill_level = max(0, min(100, int(fill_level)))
    except (TypeError, ValueError):
        return jsonify({"error": "fill_level must be 0-100"}), 400
    status = data.get("status")
    if status not in ("empty", "half", "full"):
        if fill_level <= 25:
            status = "empty"
        elif fill_level <= 75:
            status = "half"
        else:
            status = "full"
    reading = BinReading(bin_id=bin_id, fill_level=fill_level, status=status)
    db.session.add(reading)
    db.session.commit()
    return jsonify({"ok": True, "reading_id": reading.id}), 201


@api_bp.route("/bins/by-ip/<path:esp32_ip>/reading", methods=["POST"])
def submit_reading_by_ip(esp32_ip):
    """
    ESP32 can submit by its own IP (no bin_id needed).
    JSON body: { "fill_level": 0-100, "status": "empty"|"half"|"full" (optional) }
    """
    # Normalize: remove scheme if present
    ip = esp32_ip.strip()
    if ip.startswith("http://"):
        ip = ip[7:].split("/")[0]
    elif ip.startswith("https://"):
        ip = ip[8:].split("/")[0]
    bin_obj = TrashBin.query.filter_by(esp32_ip=ip, is_active=True).first()
    if not bin_obj:
        return jsonify({"error": "No bin registered with this IP"}), 404
    return submit_reading(bin_obj.id)
