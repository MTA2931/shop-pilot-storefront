from flask import Blueprint, jsonify, render_template

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("home.html")


@main_bp.get("/health")
def health():
    return jsonify({
        "success": True,
        "application": "ShopPilot Storefront",
        "status": "running",
    })  