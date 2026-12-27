
from flask import (
    Blueprint,
    abort,
    current_app,
    render_template,
    request,
)

from app.services.api_client import (
    BackendAPIError,
    get_api_client,
)


main_bp = Blueprint("main", __name__)


def extract_payload(response):
    """
    Supports common API response structures:
    {data: {...}}, {products: [...]}, or direct payloads.
    """
    if not isinstance(response, dict):
        return response

    return response.get("data", response)


def extract_products(response):
    payload = extract_payload(response)

    if isinstance(payload, list):
        return payload

    if not isinstance(payload, dict):
        return []

    products = payload.get("products")

    if products is None:
        products = payload.get("items", [])

    return products if isinstance(products, list) else []


def extract_product(response):
    payload = extract_payload(response)

    if not isinstance(payload, dict):
        return None

    product = payload.get("product")

    if isinstance(product, dict):
        return product

    return payload


@main_bp.get("/")
def home():
    products = []
    backend_available = True

    try:
        response = get_api_client().get(
            "/storefront/products",
            params={
                "page": 1,
                "per_page": 8,
            },
        )

        products = extract_products(response)

    except BackendAPIError:
        current_app.logger.warning(
            "Could not load homepage products from backend."
        )
        backend_available = False

    return render_template(
        "home.html",
        products=products,
        backend_available=backend_available,
    )


@main_bp.get("/products")
def products():
    search_query = request.args.get("search", "").strip()[:100]
    category = request.args.get("category", "").strip()[:80]

    page = request.args.get(
        "page", 1, type=int
    )

    page = max(page or 1, 1)

    per_page = 20

    try:
        response = get_api_client().get(
            "/storefront/products",
            params={
                "page": page,
                "per_page": per_page,
                "search": search_query,
                "category": category,
            },
        )

        payload = extract_payload(response)

        product_list = extract_products(response)

        pagination = payload.get("pagination", {}) if isinstance(payload, dict) else {}

        return render_template(
            "products.html",
            products=product_list,
            search_query=search_query,
            category=category,
            page=page,
            pagination=pagination,
            backend_available=True,
        )

    except BackendAPIError:
        current_app.logger.warning(
            "Could not load products from backend."
        )

        return render_template(
            "products.html",
            products=[],
            search_query=search_query,
            category=category,
            page=page,
            pagination={},
            backend_available=False,
        )


@main_bp.get("/products/<int:product_id>")
def product_detail(product_id):
    try:
        response = get_api_client().get(
            f"/storefront/products/{product_id}"
        )

        product = extract_product(response)

        if not product or not isinstance(product, dict):
            abort(404)

        return render_template(
            "product_detail.html",
            product=product,
        )

    except BackendAPIError as exc:
        if exc.status_code == 404:
            abort(404)

        current_app.logger.warning(
            "Could not load product details."
        )

        return render_template(
            "product_detail.html",
            product=None,
            backend_available=False,
        )


@main_bp.get("/about")
def about():
    return render_template("about.html")
