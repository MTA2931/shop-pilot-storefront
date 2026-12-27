from pathlib import Path

from flask import Flask, jsonify
from cachelib import FileSystemCache
from redis import Redis

from app.config import Config
from app.extensions import csrf, limiter, server_session
from app.store import get_store_settings


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be configured.")
    if not app.config.get("SHOP_API_TOKEN"):
        raise RuntimeError("SHOP_API_TOKEN must be configured.")
    if app.config["REQUEST_TIMEOUT"] <= 0:
        raise RuntimeError("REQUEST_TIMEOUT must be greater than zero.")

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    if app.config["SESSION_TYPE"] == "redis":
        redis_url = app.config.get("REDIS_URL")
        if not redis_url:
            raise RuntimeError("REDIS_URL is required for Redis sessions.")
        app.config["SESSION_REDIS"] = Redis.from_url(redis_url)
    else:
        session_directory = Path(app.config["SESSION_FILE_DIR"])
        session_directory.mkdir(parents=True, exist_ok=True)
        app.config["SESSION_TYPE"] = "cachelib"
        app.config["SESSION_CACHELIB"] = FileSystemCache(
            str(session_directory),
            threshold=1000,
        )

    server_session.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    @app.context_processor
    def inject_store_settings():
        return {"store": get_store_settings()}

    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.account import account_bp
    from app.routes.shop import shop_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(shop_bp)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "shop-pilot-storefront"})

    return app
