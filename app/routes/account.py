
from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.services.api_client import (
    BackendAPIError,
    get_api_client,
)


account_bp = Blueprint("account", __name__)


def get_customer_token():
    return session.get("customer_access_token")


def get_response_data(response):
    if not isinstance(response, dict):
        return {}

    data = response.get("data", {})

    return data if isinstance(data, dict) else {}


def require_customer():
    """
    Validate the current server-side session against
    the backend before accessing customer resources.
    """
    token = get_customer_token()

    if not token:
        return None

    try:
        response = get_api_client().get(
            "/customer/auth/me",
            customer_token=token,
        )

        data = get_response_data(response)
        account = data.get("account", {})

        customer = account.get("customer", {})

        customer_id = customer.get("id")

        if not customer_id:
            session.clear()
            return None

        # Refresh only minimal display information.
        session["customer"] = {
            "id": customer_id,
            "full_name": customer.get("full_name"),
            "phone": customer.get("phone"),
        }

        return customer

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return None

        # Do not silently invalidate a valid session
        # when the backend is temporarily unavailable.
        raise


def customer_or_login(customer_id):
    customer = require_customer()

    if not customer:
        flash(
            "برای مشاهده این صفحه ابتدا وارد حساب خود شو.",
            "error",
        )

        return None, redirect(
            url_for(
                "auth.login",
                next=request.path,
            )
        )

    if str(customer.get("id")) != str(customer_id):
        abort(403)

    return customer, None


@account_bp.get("/c/<int:customer_id>")
def profile(customer_id):
    try:
        customer, redirect_response = customer_or_login(
            customer_id
        )

        if redirect_response:
            return redirect_response

    except BackendAPIError:
        flash(
            "در حال حاضر امکان دریافت اطلاعات حساب وجود ندارد.",
            "error",
        )

        return redirect(url_for("main.home"))

    return render_template(
        "account/profile.html",
        customer=customer,
    )


@account_bp.post("/c/<int:customer_id>/profile")
def update_profile(customer_id):
    try:
        customer, redirect_response = customer_or_login(
            customer_id
        )

        if redirect_response:
            return redirect_response

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        address = request.form.get(
            "address", ""
        ).strip()

        if not full_name or len(full_name) > 120:
            flash(
                "نام و نام خانوادگی باید بین ۱ تا ۱۲۰ کاراکتر باشد.",
                "error",
            )

            return redirect(
                url_for(
                    "account.profile",
                    customer_id=customer_id,
                )
            )

        if len(address) > 500:
            flash(
                "آدرس نباید بیشتر از ۵۰۰ کاراکتر باشد.",
                "error",
            )

            return redirect(
                url_for(
                    "account.profile",
                    customer_id=customer_id,
                )
            )

        response = get_api_client().patch(
            "/customer/me",
            customer_token=get_customer_token(),
            json={
                "full_name": full_name,
                "address": address or None,
            },
        )

        updated = get_response_data(response)

        session["customer"] = {
            "id": updated.get("id", customer_id),
            "full_name": updated.get("full_name", full_name),
            "phone": updated.get("phone", customer.get("phone")),
        }

        flash(
            "اطلاعات حساب با موفقیت به‌روزرسانی شد.",
            "success",
        )

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()

            flash(
                "نشست شما منقضی شده است. دوباره وارد شوید.",
                "error",
            )

            return redirect(url_for("auth.login"))

        flash(
            exc.message,
            "error",
        )

    return redirect(
        url_for(
            "account.profile",
            customer_id=customer_id,
        )
    )


@account_bp.get("/c/<int:customer_id>/orders")
def orders(customer_id):
    page = max(request.args.get("page", 1, type=int), 1)

    try:
        customer, redirect_response = customer_or_login(
            customer_id
        )

        if redirect_response:
            return redirect_response

        response = get_api_client().get(
            "/customer/orders",
            customer_token=get_customer_token(),
            params={
                "page": page,
                "per_page": 10,
            },
        )

        data = get_response_data(response)

        order_list = data.get("orders", [])
        pagination = data.get("pagination", {})

        return render_template(
            "account/orders.html",
            customer=customer,
            orders=order_list,
            pagination=pagination,
        )

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()

            flash(
                "نشست شما منقضی شده است. دوباره وارد شوید.",
                "error",
            )

            return redirect(url_for("auth.login"))

        flash(
            "دریافت سفارش‌ها با خطا مواجه شد.",
            "error",
        )

        return redirect(
            url_for(
                "account.profile",
                customer_id=customer_id,
            )
        )


@account_bp.get(
    "/c/<int:customer_id>/orders/<string:order_number>"
)
def order_detail(customer_id, order_number):
    try:
        customer, redirect_response = customer_or_login(
            customer_id
        )

        if redirect_response:
            return redirect_response

        response = get_api_client().get(
            f"/customer/orders/{order_number}",
            customer_token=get_customer_token(),
        )

        order = get_response_data(response)

        if not order:
            abort(404)

        return render_template(
            "account/order_detail.html",
            customer=customer,
            order=order,
        )

    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()

            flash(
                "نشست شما منقضی شده است. دوباره وارد شوید.",
                "error",
            )

            return redirect(url_for("auth.login"))

        if exc.status_code == 404:
            abort(404)

        flash(
            "دریافت جزئیات سفارش با خطا مواجه شد.",
            "error",
        )

        return redirect(
            url_for(
                "account.orders",
                customer_id=customer_id,
            )
        )
