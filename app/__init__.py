from pathlib import Path

from flask import Flask, jsonify
from redis import Redis

from app.config import Config
from app.extensions import csrf, limiter, server_session


def create_app(config_class=Config):
    app = Flask(
        __name__,
        instance_relative_config=True,
    )

    app.config.from_object(config_class)

    # Required configuration
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY must be configured."
        )

    if not app.config.get("SHOP_API_TOKEN"):
        raise RuntimeError(
            "SHOP_API_TOKEN must be configured."
        )

    if app.config["REQUEST_TIMEOUT"] <= 0:
        raise RuntimeError(
            "REQUEST_TIMEOUT must be greater than zero."
        )

    # Instance directory
    Path(app.instance_path).mkdir(
        parents=True,
        exist_ok=True,
    )

    # Server-side session storage
    if app.config["SESSION_TYPE"] == "redis":
        redis_url = app.config.get("REDIS_URL")

        if not redis_url:
            raise RuntimeError(
                "REDIS_URL is required for Redis sessions."
            )

        app.config["SESSION_REDIS"] = Redis.from_url(
            redis_url
        )

    else:
        Path(
            app.config["SESSION_FILE_DIR"]
        ).mkdir(
            parents=True,
            exist_ok=True,
        )

    # Initialize extensions
    server_session.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # Blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.account import account_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(account_bp) 

    # Health check
    @app.get("/health")
    def health():
        return jsonify({
            "status": "ok",
            "service": "shop-pilot-storefront",
        })

    return app