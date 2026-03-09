"""Trash bin management routes."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app import db
from app.models import TrashBin, BinReading
from app.forms import TrashBinForm
from app.services.esp32_client import get_esp32_bin_status
from config import Config

bins_bp = Blueprint("bins", __name__)

# Same mock as dashboard when bin has no readings
MOCK_FILL_LEVELS = [15, 45, 70, 90]


def _status_from_fill(fill_level):
    if fill_level <= 25:
        return "empty"
    if fill_level <= 75:
        return "half"
    return "full"


def _normalize_status(fill_level):
    if fill_level is None:
        return "unknown"
    if fill_level <= 25:
        return "empty"
    if fill_level <= 75:
        return "half"
    return "full"


@bins_bp.route("/")
@login_required
def list_bins():
    bins = TrashBin.query.order_by(TrashBin.id).all()
    bin_list = []
    for i, bin_obj in enumerate(bins):
        latest = bin_obj.latest_reading()
        if latest:
            fill_level = latest.fill_level
            status = latest.status
        else:
            fill_level = MOCK_FILL_LEVELS[i % len(MOCK_FILL_LEVELS)]
            status = _status_from_fill(fill_level)
        bin_list.append({"bin": bin_obj, "fill_level": fill_level, "status": status})
    return render_template("bins/list.html", bin_list=bin_list)


@bins_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    count = TrashBin.query.count()
    if count >= Config.MAX_BINS:
        flash(f"Maximum number of bins ({Config.MAX_BINS}) reached.", "warning")
        return redirect(url_for("bins.list_bins"))
    form = TrashBinForm()
    if form.validate_on_submit():
        ip = form.esp32_ip.data.strip()
        if TrashBin.query.filter_by(esp32_ip=ip).first():
            flash("A bin with this ESP32 IP already exists.", "danger")
            return render_template("bins/add.html", form=form)
        lat = form.latitude.data if form.latitude.data is not None else None
        lon = form.longitude.data if form.longitude.data is not None else None
        bin_obj = TrashBin(
            name=form.name.data.strip(),
            location=form.location.data.strip(),
            esp32_ip=ip,
            latitude=lat,
            longitude=lon,
        )
        db.session.add(bin_obj)
        db.session.commit()
        flash("Trash bin added successfully.", "success")
        return redirect(url_for("bins.list_bins"))
    return render_template("bins/add.html", form=form)


@bins_bp.route("/<int:bin_id>/edit", methods=["GET", "POST"])
@login_required
def edit(bin_id):
    bin_obj = TrashBin.query.get_or_404(bin_id)
    form = TrashBinForm(obj=bin_obj)
    if form.validate_on_submit():
        ip = form.esp32_ip.data.strip()
        existing = TrashBin.query.filter_by(esp32_ip=ip).first()
        if existing and existing.id != bin_id:
            flash("A bin with this ESP32 IP already exists.", "danger")
            return render_template("bins/edit.html", form=form, bin=bin_obj)
        bin_obj.name = form.name.data.strip()
        bin_obj.location = form.location.data.strip()
        bin_obj.esp32_ip = ip
        bin_obj.latitude = form.latitude.data if form.latitude.data is not None else None
        bin_obj.longitude = form.longitude.data if form.longitude.data is not None else None
        db.session.commit()
        flash("Trash bin updated successfully.", "success")
        return redirect(url_for("bins.list_bins"))
    return render_template("bins/edit.html", form=form, bin=bin_obj)


@bins_bp.route("/<int:bin_id>/delete", methods=["POST"])
@login_required
def delete(bin_id):
    bin_obj = TrashBin.query.get_or_404(bin_id)
    db.session.delete(bin_obj)
    db.session.commit()
    flash("Trash bin removed.", "info")
    return redirect(url_for("bins.list_bins"))


@bins_bp.route("/<int:bin_id>")
@login_required
def detail(bin_id):
    bin_obj = TrashBin.query.get_or_404(bin_id)
    latest = bin_obj.latest_reading()
    if latest:
        fill_level = latest.fill_level
        status = latest.status
    else:
        fill_level = None
        status = "unknown"
    # Last N readings for chart (serialize for JSON in template)
    readings_q = bin_obj.readings.limit(50).all()
    readings = [{"fill_level": r.fill_level, "status": r.status, "recorded_at": r.recorded_at.isoformat() if r.recorded_at else None} for r in reversed(readings_q)]
    return render_template(
        "bins/detail.html",
        bin=bin_obj,
        fill_level=fill_level,
        status=status,
        last_reading=latest,
        readings=readings,
    )


@bins_bp.route("/<int:bin_id>/refresh", methods=["POST"])
@login_required
def refresh(bin_id):
    """Fetch from ESP32 and store a new reading."""
    bin_obj = TrashBin.query.get_or_404(bin_id)
    live = get_esp32_bin_status(bin_obj.esp32_ip)
    if live is None:
        flash("Could not fetch data from ESP32. Check IP and device.", "warning")
        return redirect(url_for("bins.detail", bin_id=bin_id))
    status = live["status"]
    fill_level = live.get("fill_level")
    if fill_level is None:
        fill_level = 50 if status == "half" else (0 if status == "empty" else 100)
    reading = BinReading(bin_id=bin_id, fill_level=fill_level, status=status)
    db.session.add(reading)
    db.session.commit()
    flash("Bin data refreshed from ESP32.", "success")
    return redirect(url_for("bins.detail", bin_id=bin_id))
