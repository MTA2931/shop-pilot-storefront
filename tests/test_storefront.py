import pytest

from app import create_app
from app.config import Config


class FakeAPI:
    def get(self, endpoint, *, customer_token=None, params=None):
        if endpoint == "/storefront/products":
            return {
                "success": True,
                "data": {
                    "products": [
                        {
                            "id": 7,
                            "name": "آزمایش محصول",
                            "description": "توضیحات",
                            "category": "کالای دیجیتال",
                            "price": 125000,
                            "currency": "TOMAN",
                            "available": True,
                        }
                    ],
                    "pagination": {
                        "page": (params or {}).get("page", 1),
                        "per_page": (params or {}).get("per_page", 20),
                        "total": 1,
                        "pages": 1,
                        "has_next": False,
                        "has_prev": False,
                    },
                },
            }

        if endpoint == "/storefront/products/7":
            return {
                "success": True,
                "data": {
                    "id": 7,
                    "name": "آزمایش محصول",
                    "description": "توضیحات محصول",
                    "category": "کالای دیجیتال",
                    "price": 125000,
                    "currency": "TOMAN",
                    "available": True,
                },
            }

        raise AssertionError(f"Unexpected GET endpoint: {endpoint}")


@pytest.fixture()
def app(tmp_path, monkeypatch):
    class TestConfig(Config):
        SECRET_KEY = "test-secret-key-with-sufficient-length"
        SHOP_API_TOKEN = "test-backend-token"
        SHOP_API_BASE_URL = "http://backend.test/api/v1"
        SESSION_TYPE = "filesystem"
        SESSION_FILE_DIR = str(tmp_path / "sessions")
        SESSION_COOKIE_SECURE = False
        WTF_CSRF_ENABLED = False
        RATELIMIT_ENABLED = False
        TESTING = True

    application = create_app(TestConfig)

    import app.routes.main as main_routes
    monkeypatch.setattr(main_routes, "get_api_client", lambda: FakeAPI())

    return application


@pytest.fixture()
def client(app):
    return app.test_client()


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_homepage_renders_backend_products(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "آزمایش محصول".encode() in response.data


def test_catalog_renders_product_and_pagination(client):
    response = client.get("/products?page=1&search=آزمایش&category=کالای%20دیجیتال")
    assert response.status_code == 200
    assert "آزمایش محصول".encode() in response.data
    assert "125,000".encode() in response.data


def test_product_detail_renders_product(client):
    response = client.get("/products/7")
    assert response.status_code == 200
    assert "توضیحات محصول".encode() in response.data
    assert b"/cart/items" in response.data


def test_unknown_product_is_not_found(client, monkeypatch):
    import app.routes.main as main_routes

    class MissingAPI:
        def get(self, endpoint, *, customer_token=None, params=None):
            from app.services.api_client import BackendAPIError
            raise BackendAPIError("not found", status_code=404)

    monkeypatch.setattr(main_routes, "get_api_client", lambda: MissingAPI())
    response = client.get("/products/99999")
    assert response.status_code == 404


def test_about_page_renders_store_identity(client):
    response = client.get("/about")
    assert response.status_code == 200
    assert "ShopPilot".encode() in response.data


def test_add_to_cart_requires_login_and_uses_safe_return_url(client):
    response = client.post(
        "/cart/items",
        data={
            "product_id": "7",
            "quantity": "1",
            "return_to": "https://evil.example/steal",
        },
    )
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login?next=/cart")


def test_order_receipt_shows_configured_bank_transfer_details(client, app, monkeypatch):
    monkeypatch.setenv("BANK_NAME", "بانک آزمایشی")
    monkeypatch.setenv("BANK_ACCOUNT_HOLDER", "فروشگاه نمونه")
    monkeypatch.setenv("BANK_CARD_NUMBER", "6037-0000-0000-0000")
    monkeypatch.setenv("BANK_IBAN", "IR000000000000000000000000")
    monkeypatch.setenv("PAYMENT_INSTRUCTIONS", "مبلغ را دقیق واریز کنید.")

    class OrderAPI:
        def get(self, endpoint, *, customer_token=None, params=None):
            if endpoint == "/customer/auth/me":
                return {"success": True, "data": {"account": {"customer": {"id": 4, "full_name": "مشتری", "phone": "09120000000"}}}}
            if endpoint == "/customer/orders/ORD-TEST":
                return {"success": True, "data": {
                    "order_number": "ORD-TEST",
                    "items": [{"product_name": "محصول تست", "quantity": 1, "subtotal": 125000}],
                    "total_amount": 125000,
                    "payment_status": "awaiting_receipt",
                    "payment_deadline": "2026-12-27 21:00",
                    "status": "pending",
                    "status_label": "در انتظار پرداخت",
                    "created_at": "2026-12-27",
                }}
            raise AssertionError(f"Unexpected endpoint: {endpoint}")

    import app.routes.shop as shop_routes
    monkeypatch.setattr(shop_routes, "get_api_client", lambda: OrderAPI())

    with client.session_transaction() as sess:
        sess["customer_access_token"] = "test-customer-token"
        sess["customer"] = {"id": 4, "full_name": "مشتری", "phone": "09120000000"}

    response = client.get("/orders/ORD-TEST")
    assert response.status_code == 200
    assert "بانک آزمایشی".encode() in response.data
    assert "6037-0000-0000-0000".encode() in response.data
    assert "IR000000000000000000000000".encode() in response.data
    assert "مبلغ را دقیق واریز کنید.".encode() in response.data


def test_api_client_does_not_follow_backend_redirects(app, monkeypatch):
    from app.services import api_client

    captured = {}

    class RedirectResponse:
        status_code = 302
        ok = True
        text = "Found"

        def json(self):
            return {}

    class FakeHTTPSession:
        def __init__(self):
            self.headers = {}

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def request(self, **kwargs):
            captured.update(kwargs)
            return RedirectResponse()

    monkeypatch.setattr(api_client.requests, "Session", FakeHTTPSession)

    with app.app_context():
        client = api_client.APIClient()
        with pytest.raises(api_client.BackendAPIError) as error:
            client.get("/customer/auth/me", customer_token="private-customer-token")

    assert error.value.status_code == 302
    assert captured["allow_redirects"] is False
    assert captured["headers"]["X-Customer-Access-Token"] == "private-customer-token"


def test_login_redirect_rejects_backslash_host_confusion():
    from app.routes.auth import is_safe_redirect

    assert not is_safe_redirect("/\\\\evil.example/path")
    assert not is_safe_redirect("//evil.example/path")
    assert not is_safe_redirect("https://evil.example/path")
    assert is_safe_redirect("/c/12/orders")
