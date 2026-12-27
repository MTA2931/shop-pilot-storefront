import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "")

    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    SHOP_API_BASE_URL = os.getenv(
        "SHOP_API_BASE_URL",
        "http://127.0.0.1:5000/api/v1",
    ).rstrip("/")

    SHOP_API_TOKEN = os.getenv("SHOP_API_TOKEN", "")

    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "10"))

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = (
        os.getenv("COOKIE_SECURE", "false").lower() == "true"
    )

    MAX_CONTENT_LENGTH = 5 * 1024 * 1024