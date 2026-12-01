import json
from pathlib import Path
from flask import current_app


def get_runtime_settings() -> dict:
    defaults = {
        "ml_high_priority_threshold": float(
            current_app.config.get("ML_HIGH_PRIORITY_THRESHOLD", 75)
        ),
        "ml_medium_priority_threshold": float(
            current_app.config.get("ML_MEDIUM_PRIORITY_THRESHOLD", 40)
        ),
        "followup_stale_days": int(current_app.config.get("FOLLOWUP_STALE_DAYS", 3)),
        "auto_predict_on_lead_change": True,
        "enable_local_scheduler": bool(
            current_app.config.get("ENABLE_LOCAL_SCHEDULER", True)
        ),
    }
    settings_path = Path(current_app.config["SETTINGS_FILE"])
    if settings_path.exists():
        try:
            with open(settings_path, "r", encoding="utf-8") as f:
                stored = json.load(f)
            defaults.update(stored)
        except (OSError, json.JSONDecodeError):
            pass
    return defaults


def update_runtime_settings(payload: dict) -> dict:
    current = get_runtime_settings()
    if "ml_high_priority_threshold" in payload:
        high = float(payload["ml_high_priority_threshold"])
        if not 50 <= high <= 99:
            raise ValueError("High priority threshold must be between 50 and 99.")
        current["ml_high_priority_threshold"] = high

    if "ml_medium_priority_threshold" in payload:
        med = float(payload["ml_medium_priority_threshold"])
        if not 10 <= med < current["ml_high_priority_threshold"]:
            raise ValueError(
                "Medium priority threshold must be >= 10 and lower than high priority threshold."
            )
        current["ml_medium_priority_threshold"] = med

    if "followup_stale_days" in payload:
        days = int(payload["followup_stale_days"])
        if not 1 <= days <= 30:
            raise ValueError("Follow-up stale days must be between 1 and 30.")
        current["followup_stale_days"] = days

    if "auto_predict_on_lead_change" in payload:
        current["auto_predict_on_lead_change"] = bool(
            payload["auto_predict_on_lead_change"]
        )

    settings_path = Path(current_app.config["SETTINGS_FILE"])
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    with open(settings_path, "w", encoding="utf-8") as f:
        json.dump(current, f, indent=2)
    return current
