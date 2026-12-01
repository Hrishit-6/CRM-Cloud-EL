import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent


def _normalize_database_url(raw_url: str | None) -> str:
    if not raw_url:
        sqlite_path = BASE_DIR / "crm_local.db"
        return f"sqlite:///{sqlite_path.as_posix()}"
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-crm-secret-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=12)
    JWT_BLACKLIST_ENABLED = True

    SQLALCHEMY_DATABASE_URI = _normalize_database_url(os.getenv("DATABASE_URL"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = (
        {"pool_pre_ping": True, "pool_size": 3, "max_overflow": 2}
        if SQLALCHEMY_DATABASE_URI.startswith("postgresql")
        else {"pool_pre_ping": True}
    )

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        ).split(",")
        if origin.strip()
    ]

    ML_HIGH_PRIORITY_THRESHOLD = float(os.getenv("ML_HIGH_PRIORITY_THRESHOLD", "75"))
    ML_MEDIUM_PRIORITY_THRESHOLD = float(os.getenv("ML_MEDIUM_PRIORITY_THRESHOLD", "40"))
    FOLLOWUP_STALE_DAYS = int(os.getenv("FOLLOWUP_STALE_DAYS", "3"))
    ENABLE_LOCAL_SCHEDULER = os.getenv("ENABLE_LOCAL_SCHEDULER", "true").lower() == "true"
    SETTINGS_FILE = str(BASE_DIR / "runtime_settings.json")


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    ENABLE_LOCAL_SCHEDULER = False
