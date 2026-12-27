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
    assert response.headers["Location"].startswith("/login?next=%2Fcart")
