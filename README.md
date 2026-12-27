# ShopPilot Storefront

Flask server-rendered storefront for an individual ShopPilot store. The storefront talks to the ShopPilot backend only through its versioned REST API and never accesses the backend database directly.

## Features

- Persian RTL storefront with configurable identity and theme
- Server-rendered homepage, catalog, search, category filter and product detail
- Customer registration, login, logout, profile and website order history
- Server-side customer sessions (Filesystem or Redis)
- Cart, checkout and payment receipt upload
- CSRF protection, rate limits and secure session-cookie defaults
- Receipt submission remains pending until an administrator reviews it

## Requirements

- Python 3.12+
- A running ShopPilot backend with customer and storefront API routes enabled
- A dedicated backend API bearer token for this store

## Local setup (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `SECRET_KEY`, `SHOP_API_BASE_URL` and `SHOP_API_TOKEN`. Generate a secret with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

For local HTTP development, use `FLASK_DEBUG=true` and `COOKIE_SECURE=false`. Start the backend first, then run:

```powershell
python run.py
```

The storefront listens on `http://127.0.0.1:5001` by default.

## Production

- Use HTTPS, `FLASK_DEBUG=false`, `COOKIE_SECURE=true`, and unique high-entropy secrets.
- Use a store-specific backend API token. Never expose it or customer access tokens to browser JavaScript.
- Filesystem sessions are suitable only for one application instance with persistent, private storage. Use Redis for multiple workers/instances by setting `SESSION_TYPE=redis` and `REDIS_URL`.
- Configure `RATELIMIT_STORAGE_URI` to Redis in multi-worker production.
- Run behind a production WSGI server and reverse proxy; do not use Flask's development server.
- Allow request bodies up to 6 MB at the proxy. The backend enforces the 5 MB receipt-file limit.
- Keep environment files, session files, logs and backups outside public/static directories.

## Store customization

The `STORE_*` environment variables in `.env.example` configure store name, description, tagline, logo, theme colors and currency label. Each shop deployment should have its own environment, API token, session store and domain.

## Payment flow

1. Checkout creates a website order with payment status `awaiting_receipt`.
2. The customer uploads a JPEG, PNG or WEBP receipt (maximum 5 MB).
3. The backend marks it `submitted`; upload is not payment approval.
4. An administrator reviews and approves or rejects the receipt.

There is currently no online payment gateway or OTP flow.

## Tests

```powershell
pip install pytest
pytest -q
```

## Main routes

| Route | Purpose |
|---|---|
| `/` | Store homepage |
| `/products` | Product catalog |
| `/products/<id>` | Product detail |
| `/about` | Store information |
| `/login`, `/register`, `/logout` | Authentication |
| `/c/<customer_id>` | Customer profile |
| `/c/<customer_id>/orders` | Customer order history |
| `/cart`, `/checkout` | Cart and checkout |
| `/orders/<order_number>` | Order and receipt status |
| `/health` | Process health check |
