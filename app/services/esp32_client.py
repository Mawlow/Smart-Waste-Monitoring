"""Service to fetch waste level data from ESP32 devices."""
import requests
from flask import current_app


def get_esp32_bin_status(esp32_ip: str) -> dict | None:
    """
    Fetch current waste level from an ESP32 at the given IP.
    Expects ESP32 to expose an HTTP endpoint returning JSON like:
    { "fill_level": 0-100, "status": "empty"|"half"|"full" }
    Returns None if request fails or IP is invalid.
    """
    if not esp32_ip or not esp32_ip.strip():
        return None
    base = esp32_ip.strip().rstrip("/")
    if not base.startswith("http"):
        base = f"http://{base}"
    url = f"{base}/status"
    try:
        r = requests.get(url, timeout=current_app.config.get("ESP32_REQUEST_TIMEOUT", 5))
        r.raise_for_status()
        data = r.json()
        fill = data.get("fill_level")
        status = data.get("status")
        if fill is not None:
            fill = max(0, min(100, int(fill)))
        if status not in ("empty", "half", "full") and fill is not None:
            if fill <= 25:
                status = "empty"
            elif fill <= 75:
                status = "half"
            else:
                status = "full"
        return {"fill_level": fill, "status": status or "empty"}
    except Exception:
        return None
