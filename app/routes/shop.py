
import re
from urllib.parse import quote, urlsplit

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    abort,
)

from app.services.api_client import (
    get_api_client,
    BackendAPIError,
)


shop_bp = Blueprint("shop", __name__)


_ORDER_NUMBER_PATTERN = re.compile(r"^#[0-9]{1,31}$")


def normalize_order_number(value):
    if not isinstance(value, str) or not _ORDER_NUMBER_PATTERN.fullmatch(value):
        abort(404)
    return value


def order_api_endpoint(order_number, suffix=""):
    safe_number = quote(normalize_order_number(order_number), safe="")
    return f"/customer/orders/{safe_number}{suffix}"


def get_customer_token():
    return session.get("customer_access_token")


def get_response_data(response):
    if not isinstance(response, dict):
        return {}

    return response.get("data") or {}


def require_customer():
    token = get_customer_token()

    if not token:
        return None

    try:
        response = get_api_client().get(
            "/customer/auth/me",
            customer_token=token,
        )

        data = get_response_data(response)
        account = data.get("account") or {}
        customer = account.get("customer") or {}

        if not customer.get("id"):
            session.clear()
            return None

        session["customer"] = {
            "id": customer.get("id"),
            "full_name": customer.get("full_name", ""),
            "phone": account.get("phone", ""),
        }

        return customer

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return None

        raise


def safe_local_return(value, fallback):
    if not value:
        return fallback
    parsed = urlsplit(value)
    if (
        parsed.scheme
        or parsed.netloc
        or not value.startswith("/")
        or value.startswith("//")
        or "\\" in value
        or any(ord(char) < 32 for char in value)
    ):
        return fallback
    return value


def customer_login_required():
    customer = require_customer()

    if not customer:
        return None

    return customer


def get_cart():
    response = get_api_client().get(
        "/customer/cart",
        customer_token=get_customer_token(),
    )

    return get_response_data(response)


def handle_api_error(exc, default_message):
    if exc.status_code == 401:
        session.clear()
        flash("نشست شما منقضی شده است. دوباره وارد شوید.", "warning")
        return redirect(url_for("auth.login"))

    if exc.status_code == 404:
        flash("اطلاعات موردنظر پیدا نشد.", "warning")
        return redirect(url_for("main.products"))

    flash(exc.message or default_message, "error")
    return None


@shop_bp.get("/cart")
def cart():
    customer = customer_login_required()

    if not customer:
        return redirect(
            url_for("auth.login", next=request.path)
        )

    try:
        cart_data = get_cart()

        return render_template(
            "shop/cart.html",
            cart=cart_data,
            items=cart_data.get("items", []),
            summary=cart_data.get("summary", {}),
        )

    except BackendAPIError as exc:
        result = handle_api_error(
            exc,
            "دریافت سبد خرید ناموفق بود.",
        )

        return result or redirect(url_for("shop.cart"))


@shop_bp.post("/cart/items")
def add_to_cart():
    return_to = safe_local_return(
        request.form.get("return_to"),
        url_for("shop.cart"),
    )
    customer = customer_login_required()

    if not customer:
        return redirect(url_for("auth.login", next=return_to))

    product_id = request.form.get("product_id", type=int)
    quantity = request.form.get("quantity", default=1, type=int)

    if not product_id or product_id <= 0:
        flash("محصول انتخاب‌شده معتبر نیست.", "error")
        return redirect(return_to)

    if not quantity or quantity <= 0:
        flash("تعداد محصول باید حداقل یک عدد باشد.", "error")
        return redirect(return_to)

    try:
        get_api_client().post(
            "/customer/cart/items",
            customer_token=get_customer_token(),
            json={
                "product_id": product_id,
                "quantity": quantity,
            },
        )

        flash("محصول به سبد خرید اضافه شد.", "success")

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            flash("لطفاً دوباره وارد حساب خود شوید.", "warning")
            return redirect(url_for("auth.login"))

        flash(exc.message, "error")

    return redirect(return_to)


@shop_bp.post("/cart/items/<int:product_id>")
def update_cart_item(product_id):
    customer = customer_login_required()

    if not customer:
        return redirect(
            url_for("auth.login", next=url_for("shop.cart"))
        )

    quantity = request.form.get("quantity", type=int)

    if not quantity or quantity <= 0:
        flash("تعداد محصول معتبر نیست.", "error")
        return redirect(url_for("shop.cart"))

    try:
        get_api_client().patch(
            f"/customer/cart/items/{product_id}",
            customer_token=get_customer_token(),
            json={"quantity": quantity},
        )

        flash("تعداد محصول به‌روزرسانی شد.", "success")

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return redirect(url_for("auth.login"))

        flash(exc.message, "error")

    return redirect(url_for("shop.cart"))


@shop_bp.post("/cart/items/<int:product_id>/remove")
def remove_cart_item(product_id):
    customer = customer_login_required()

    if not customer:
        return redirect(
            url_for("auth.login", next=url_for("shop.cart"))
        )

    try:
        get_api_client().delete(
            f"/customer/cart/items/{product_id}",
            customer_token=get_customer_token(),
        )

        flash("محصول از سبد خرید حذف شد.", "success")

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return redirect(url_for("auth.login"))

        flash(exc.message, "error")

    return redirect(url_for("shop.cart"))


@shop_bp.post("/cart/clear")
def clear_cart():
    customer = customer_login_required()

    if not customer:
        return redirect(
            url_for("auth.login", next=url_for("shop.cart"))
        )

    try:
        get_api_client().delete(
            "/customer/cart",
            customer_token=get_customer_token(),
        )

        flash("سبد خرید خالی شد.", "success")

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return redirect(url_for("auth.login"))

        flash(exc.message, "error")

    return redirect(url_for("shop.cart"))


@shop_bp.get("/checkout")
def checkout():
    customer = customer_login_required()

    if not customer:
        return redirect(
            url_for("auth.login", next=request.path)
        )

    try:
        cart_data = get_cart()
        items = cart_data.get("items", [])

        if not items:
            flash("سبد خرید شما خالی است.", "warning")
            return redirect(url_for("shop.cart"))

        profile_response = get_api_client().get(
            "/customer/me",
            customer_token=get_customer_token(),
        )

        profile = get_response_data(profile_response)

        return render_template(
            "shop/checkout.html",
            cart=cart_data,
            items=items,
            summary=cart_data.get("summary", {}),
            profile=profile,
        )

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return redirect(url_for("auth.login"))

        flash(exc.message, "error")
        return redirect(url_for("shop.cart"))


@shop_bp.post("/checkout")
def submit_checkout():
    customer = customer_login_required()

    if not customer:
        return redirect(
            url_for("auth.login", next=url_for("shop.checkout"))
        )

    delivery_address = request.form.get(
        "delivery_address", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

    if not delivery_address:
        flash("وارد کردن آدرس ارسال الزامی است.", "error")
        return redirect(url_for("shop.checkout"))

    if len(delivery_address) > 2000:
        flash("آدرس واردشده بیش از حد طولانی است.", "error")
        return redirect(url_for("shop.checkout"))

    if len(description) > 1000:
        flash("توضیحات سفارش نباید بیشتر از ۱۰۰۰ کاراکتر باشد.", "error")
        return redirect(url_for("shop.checkout"))

    try:
        response = get_api_client().post(
            "/customer/checkout",
            customer_token=get_customer_token(),
            json={
                "delivery_address": delivery_address,
                "description": description,
            },
        )

        order = get_response_data(response)
        order_number = order.get("order_number")

        if not order_number:
            flash("سفارش ثبت شد، اما دریافت شماره سفارش ناموفق بود.", "warning")
            return redirect(url_for("shop.cart"))

        flash(
            "سفارش شما ثبت شد. اکنون می‌توانید رسید پرداخت را ارسال کنید.",
            "success",
        )

        return redirect(
            url_for(
                "shop.order_receipt",
                order_number=order_number,
            )
        )

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return redirect(url_for("auth.login"))

        flash(exc.message, "error")
        return redirect(url_for("shop.checkout"))


@shop_bp.get("/orders/<string:order_number>")
def order_receipt(order_number):
    customer = customer_login_required()

    if not customer:
        return redirect(
            url_for(
                "auth.login",
                next=request.path,
            )
        )

    try:
        response = get_api_client().get(
            order_api_endpoint(order_number),
            customer_token=get_customer_token(),
        )

        order = get_response_data(response)

        if not order:
            abort(404)

        return render_template(
            "shop/order_receipt.html",
            order=order,
        )

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return redirect(url_for("auth.login"))

        if exc.status_code == 404:
            abort(404)

        flash(exc.message, "error")
        return redirect(url_for("account.orders", customer_id=session.get("customer", {}).get("id")))


@shop_bp.post("/orders/<string:order_number>/receipt")
def upload_receipt(order_number):
    customer = customer_login_required()

    if not customer:
        return redirect(
            url_for(
                "auth.login",
                next=request.path,
            )
        )

    receipt = request.files.get("receipt")

    if not receipt or not receipt.filename:
        flash("لطفاً تصویر رسید پرداخت را انتخاب کنید.", "error")
        return redirect(
            url_for(
                "shop.order_receipt",
                order_number=order_number,
            )
        )

    allowed_mimes = {
        "image/jpeg",
        "image/png",
        "image/webp",
    }

    if receipt.mimetype not in allowed_mimes:
        flash(
            "فرمت تصویر باید JPEG، PNG یا WEBP باشد.",
            "error",
        )
        return redirect(
            url_for(
                "shop.order_receipt",
                order_number=order_number,
            )
        )

    # Read at most 5 MB + 1 byte and verify the actual file signature.
    content = receipt.stream.read(5 * 1024 * 1024 + 1)

    if len(content) > 5 * 1024 * 1024:
        flash("حجم تصویر نباید بیشتر از ۵ مگابایت باشد.", "error")
        return redirect(url_for("shop.order_receipt", order_number=order_number))

    signatures = {
        "image/jpeg": content.startswith(bytes.fromhex("FFD8FF")),
        "image/png": content.startswith(bytes.fromhex("89504E470D0A1A0A")),
        "image/webp": (
            len(content) >= 12
            and content[:4] == b"RIFF"
            and content[8:12] == b"WEBP"
        ),
    }
    if not signatures.get(receipt.mimetype, False):
        flash("محتوای فایل با فرمت تصویر انتخاب‌شده مطابقت ندارد.", "error")
        return redirect(url_for("shop.order_receipt", order_number=order_number))

    receipt.stream.seek(0)

    try:
        get_api_client().upload(
            order_api_endpoint(order_number, "/receipt"),
            customer_token=get_customer_token(),
            file=receipt,
            field_name="receipt",
        )

        flash(
            "رسید شما ارسال شد و در انتظار بررسی مدیر فروشگاه است.",
            "success",
        )

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return redirect(url_for("auth.login"))

        flash(exc.message, "error")

    return redirect(
        url_for(
            "shop.order_receipt",
            order_number=order_number,
        )
    )
