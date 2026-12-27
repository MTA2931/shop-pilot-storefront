from typing import Any

import requests
from flask import current_app


class BackendAPIError(Exception):
    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        details: Any = None,
    ):
        super().__init__(message)

        self.message = message
        self.status_code = status_code
        self.details = details


class APIClient:
    def __init__(self):
        self.base_url = current_app.config[
            "SHOP_API_BASE_URL"
        ].rstrip("/")

        self.api_token = current_app.config[
            "SHOP_API_TOKEN"
        ]

        self.timeout = current_app.config[
            "REQUEST_TIMEOUT"
        ]

    def _request(
        self,
        method: str,
        endpoint: str,
        *,
        customer_token: str | None = None,
        params: dict | None = None,
        json: dict | list | None = None,
        files: dict | None = None,
        data: dict | None = None,
    ):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        headers = {}

        if customer_token:
            headers["X-Customer-Access-Token"] = customer_token

        try:
            # One short-lived HTTP session per API operation. Never follow
            # redirects: the backend must not redirect bearer/customer tokens
            # to another host or silently turn API calls into HTML responses.
            with requests.Session() as http_session:
                http_session.headers.update({
                    "Accept": "application/json",
                    "Authorization": f"Bearer {self.api_token}",
                })
                response = http_session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=json,
                    files=files,
                    data=data,
                    timeout=self.timeout,
                    allow_redirects=False,
                )

                if response.status_code == 204:
                    return None

                try:
                    result = response.json()
                except ValueError:
                    result = response.text

                if not 200 <= response.status_code < 300:
                    message = "درخواست به سرور با خطا مواجه شد."

                    if isinstance(result, dict):
                        message = (
                            result.get("message")
                            or result.get("error")
                            or message
                        )

                    raise BackendAPIError(
                        message=message,
                        status_code=response.status_code,
                        details=result,
                    )

                return result

        except requests.Timeout as exc:
            raise BackendAPIError(
                "ارتباط با سرور بیش از حد طول کشید."
            ) from exc

        except requests.ConnectionError as exc:
            raise BackendAPIError(
                "امکان برقراری ارتباط با سرور فروشگاه وجود ندارد."
            ) from exc

        except requests.RequestException as exc:
            raise BackendAPIError(
                "خطا در ارتباط با سرور فروشگاه."
            ) from exc

    def get(
        self,
        endpoint: str,
        *,
        customer_token: str | None = None,
        params: dict | None = None,
    ):
        return self._request(
            "GET",
            endpoint,
            customer_token=customer_token,
            params=params,
        )

    def post(
        self,
        endpoint: str,
        *,
        customer_token: str | None = None,
        json: dict | list | None = None,
        data: dict | None = None,
    ):
        return self._request(
            "POST",
            endpoint,
            customer_token=customer_token,
            json=json,
            data=data,
        )

    def patch(
        self,
        endpoint: str,
        *,
        customer_token: str | None = None,
        json: dict | None = None,
    ):
        return self._request(
            "PATCH",
            endpoint,
            customer_token=customer_token,
            json=json,
        )

    def delete(
        self,
        endpoint: str,
        *,
        customer_token: str | None = None,
    ):
        return self._request(
            "DELETE",
            endpoint,
            customer_token=customer_token,
        )

    def upload(
        self,
        endpoint: str,
        *,
        customer_token: str,
        file,
        field_name: str = "receipt",
    ):
        files = {
            field_name: (
                file.filename,
                file.stream,
                file.mimetype,
            )
        }

        return self._request(
            "POST",
            endpoint,
            customer_token=customer_token,
            files=files,
        )


def get_api_client() -> APIClient:
    return APIClient()