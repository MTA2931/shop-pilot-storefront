import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {
        "1", "true", "yes", "on"
    }


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "")

    DEBUG = env_bool("FLASK_DEBUG", False)

    SHOP_API_BASE_URL = os.getenv(
        "SHOP_API_BASE_URL",
        "http://127.0.0.1:5000/api/v1",
    ).rstrip("/")

    SHOP_API_TOKEN = os.getenv("SHOP_API_TOKEN", "")

    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "10"))

    # Session security
    SESSION_TYPE = os.getenv("SESSION_TYPE", "filesystem")
    SESSION_FILE_DIR = os.getenv(
        "SESSION_FILE_DIR",
        str(BASE_DIR / "instance" / "sessions"),
    )
    SESSION_PERMANENT = True
    SESSION_USE_SIGNER = True
    SESSION_KEY_PREFIX = "shoppilot:"
    CUSTOMER_SESSION_LIFETIME = int(os.getenv("CUSTOMER_SESSION_LIFETIME", "3600"))
    PERMANENT_SESSION_LIFETIME = CUSTOMER_SESSION_LIFETIME

    SESSION_COOKIE_NAME = "shoppilot_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = env_bool(
        "COOKIE_SECURE",
        not env_bool("FLASK_DEBUG", False),
    )
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_PATH = "/"

    # CSRF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 60 * 60 * 2

    # Rate limiting
    RATELIMIT_STORAGE_URI = os.getenv(
        "RATELIMIT_STORAGE_URI",
        "memory://",
    )
    RATELIMIT_HEADERS_ENABLED = True

    # Uploads
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024  # Multipart overhead; backend limits the file itself to 5 MB.

    # Optional Redis session backend
    REDIS_URL = os.getenv("REDIS_URL", "")