from urllib.parse import urlsplit

from flask import (
    current_app,
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.extensions import limiter
from app.services.api_client import (
    BackendAPIError,
    get_api_client,
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/",
)


def get_response_data(response):
    if not isinstance(response, dict):
        return {}

    data = response.get("data", {})

    return data if isinstance(data, dict) else {}


def get_customer_access_token():
    return session.get("customer_access_token")


def is_safe_redirect(target):
    if not target:
        return False

    parsed = urlsplit(target)

    return (
        not parsed.scheme
        and not parsed.netloc
        and target.startswith("/")
        and not target.startswith("//")
        and "\\" not in target
        and not any(ord(char) < 32 for char in target)
    )


def get_safe_next_url():
    target = request.form.get("next") or request.args.get("next", "")

    if is_safe_redirect(target):
        return target

    return url_for("main.home")


def redirect_if_authenticated():
    token = get_customer_access_token()
    if not token:
        return None

    try:
        get_api_client().get(
            "/customer/auth/me",
            customer_token=token,
        )
        return redirect(url_for("main.home"))
    except BackendAPIError as exc:
        if exc.status_code == 401:
            session.clear()
            return None

        flash(
            "در حال حاضر امکان بررسی نشست قبلی وجود ندارد. دوباره تلاش کنید.",
            "error",
        )
        return None


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    existing_session_redirect = redirect_if_authenticated()
    if existing_session_redirect:
        return existing_session_redirect

    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not phone or not password:
            flash(
                "شماره موبایل و رمز عبور الزامی هستند.",
                "error",
            )

            return render_template("auth/login.html")

        try:
            response = get_api_client().post(
                "/customer/auth/login",
                json={
                    "phone": phone,
                    "password": password,
                },
            )

            data = get_response_data(response)

            access_token = data.get("access_token")
            account = data.get("account", {})

            if not access_token:
                flash(
                    "پاسخ سرور معتبر نیست. لطفاً دوباره تلاش کن.",
                    "error",
                )

                return render_template("auth/login.html")

            # Rotate the server-side session identifier before authentication.
            current_app.session_interface.regenerate(session)
            session.clear()

            # Customer token stays in server-side session.
            session["customer_access_token"] = access_token

            # Store only minimal non-sensitive display data.
            customer = account.get("customer", {})

            session["customer"] = {
                "id": customer.get("id"),
                "full_name": customer.get("full_name"),
                "phone": customer.get("phone"),
            }

            session.permanent = True

            flash(
                "با موفقیت وارد حساب کاربری شدی.",
                "success",
            )

            return redirect(get_safe_next_url())

        except BackendAPIError as exc:
            flash(
                exc.message,
                "error",
            )

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def register():
    existing_session_redirect = redirect_if_authenticated()
    if existing_session_redirect:
        return existing_session_redirect

    if request.method == "POST":
        full_name = request.form.get(
            "full_name", ""
        ).strip()

        phone = request.form.get(
            "phone", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        password_confirmation = request.form.get(
            "password_confirmation", ""
        )

        if not full_name or not phone or not password:
            flash(
                "تمام فیلدهای ضروری را تکمیل کن.",
                "error",
            )

            return render_template("auth/register.html")

        if len(full_name) > 120:
            flash(
                "نام و نام خانوادگی بیش از حد طولانی است.",
                "error",
            )

            return render_template("auth/register.html")

        if len(phone) > 32:
            flash(
                "شماره موبایل معتبر نیست.",
                "error",
            )

            return render_template("auth/register.html")

        if password != password_confirmation:
            flash(
                "رمز عبور و تکرار آن یکسان نیستند.",
                "error",
            )

            return render_template("auth/register.html")

        if len(password) < 8:
            flash(
                "رمز عبور باید حداقل ۸ کاراکتر باشد.",
                "error",
            )

            return render_template("auth/register.html")

        try:
            response = get_api_client().post(
                "/customer/auth/register",
                json={
                    "full_name": full_name,
                    "phone": phone,
                    "password": password,
                },
            )

            data = get_response_data(response)

            access_token = data.get("access_token")
            account = data.get("account", {})

            if not access_token:
                flash(
                    "پاسخ سرور معتبر نیست. لطفاً دوباره تلاش کن.",
                    "error",
                )

                return render_template("auth/register.html")

            current_app.session_interface.regenerate(session)
            session.clear()

            session["customer_access_token"] = access_token

            customer = account.get("customer", {})

            session["customer"] = {
                "id": customer.get("id"),
                "full_name": customer.get("full_name"),
                "phone": customer.get("phone"),
            }

            session.permanent = True

            flash(
                "حساب کاربری با موفقیت ایجاد شد.",
                "success",
            )

            return redirect(url_for("main.home"))

        except BackendAPIError as exc:
            flash(
                exc.message,
                "error",
            )

    return render_template("auth/register.html")


@auth_bp.post("/logout")
@limiter.limit("10 per minute")
def logout():
    customer_token = get_customer_access_token()

    try:
        if customer_token:
            get_api_client().post(
                "/customer/auth/logout",
                customer_token=customer_token,
            )

    except BackendAPIError:
        # Local logout must still complete even if
        # the backend is temporarily unavailable.
        pass

    session.clear()

    flash(
        "از حساب کاربری خارج شدی.",
        "success",
    )

    return redirect(url_for("main.home"))