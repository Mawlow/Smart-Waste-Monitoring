"""Main routes: dashboard and home."""
from flask import Blueprint, render_template
from flask_login import login_required, current_user

from app.models import TrashBin

main_bp = Blueprint("main", __name__)

# Mock fill levels when bin has no real data (short green → long red)
MOCK_FILL_LEVELS = [15, 45, 70, 90]


def _status_from_fill(fill_level):
    if fill_level <= 25:
        return "empty"
    if fill_level <= 75:
        return "half"
    return "full"


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    bins = TrashBin.query.filter_by(is_active=True).order_by(TrashBin.id).all()
    bin_statuses = []
    candle_data = []
    for i, bin_obj in enumerate(bins):
        latest = bin_obj.latest_reading()
        if latest:
            fill_level = latest.fill_level
            status = latest.status
        else:
            fill_level = MOCK_FILL_LEVELS[i % len(MOCK_FILL_LEVELS)]
            status = _status_from_fill(fill_level)
        bin_statuses.append({
            "bin": bin_obj,
            "fill_level": fill_level,
            "status": status,
            "last_reading": latest,
        })
        candle_data.append({
            "bin_id": bin_obj.id,
            "bin_name": bin_obj.name,
            "fill_level": fill_level if fill_level is not None else MOCK_FILL_LEVELS[i % len(MOCK_FILL_LEVELS)],
            "status": status,
        })
    # Bins with lat/long for map (pin color = status: green/orange/red); JSON-serializable for template
    map_bins = []
    for b in bin_statuses:
        bin_obj = b["bin"]
        if bin_obj.latitude is not None and bin_obj.longitude is not None:
            map_bins.append({
                "bin": {"id": bin_obj.id, "name": bin_obj.name, "location": bin_obj.location, "latitude": bin_obj.latitude, "longitude": bin_obj.longitude},
                "status": b["status"],
                "fill_level": b["fill_level"],
            })
    return render_template(
        "dashboard.html",
        bin_statuses=bin_statuses,
        candle_data=candle_data,
        map_bins=map_bins,
    )
