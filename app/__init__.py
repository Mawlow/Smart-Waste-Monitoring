"""Flask application factory."""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()


def create_app(config_class=Config):
    """Create and configure the Flask app."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure instance folder exists for SQLite
    from pathlib import Path
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "info"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    with app.app_context():
        db.create_all()

    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.bins import bins_bp
    from app.routes.api import api_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(main_bp)
    app.register_blueprint(bins_bp, url_prefix="/bins")
    app.register_blueprint(api_bp, url_prefix="/api")

    from app.models import TrashBin

    @app.context_processor
    def inject_notification_bins():
        """Bins that are full, for nav notification icon (logged-in only)."""
        from flask_login import current_user
        if not current_user.is_authenticated:
            return {"notification_bins": [], "notification_count": 0}
        bins = TrashBin.query.filter_by(is_active=True).order_by(TrashBin.id).all()
        full_bins = []
        for b in bins:
            r = b.latest_reading()
            if r and r.status == "full":
                full_bins.append({"bin": b, "status": r.status, "fill_level": r.fill_level})
        return {
            "notification_bins": full_bins,
            "notification_count": len(full_bins),
        }

    _start_esp32_poller(app)

    return app


def _start_esp32_poller(app):
    """Background thread that polls each ESP32 and stores readings."""
    import os
    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return

    import threading
    import time as _time

    def poll_loop():
        interval = app.config.get("ESP32_POLL_INTERVAL", 10)
        while True:
            _time.sleep(interval)
            try:
                with app.app_context():
                    from app.models import TrashBin, BinReading
                    from app.services.esp32_client import get_esp32_bin_status
                    bins = TrashBin.query.filter_by(is_active=True).all()
                    for bin_obj in bins:
                        try:
                            data = get_esp32_bin_status(bin_obj.esp32_ip)
                            if data and data.get("fill_level") is not None:
                                reading = BinReading(
                                    bin_id=bin_obj.id,
                                    fill_level=data["fill_level"],
                                    status=data["status"],
                                )
                                db.session.add(reading)
                                db.session.commit()
                        except Exception:
                            db.session.rollback()
            except Exception:
                pass

    t = threading.Thread(target=poll_loop, daemon=True)
    t.start()
