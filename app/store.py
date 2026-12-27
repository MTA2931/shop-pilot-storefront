import os
import re
from dataclasses import dataclass


_HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _color(name: str, default: str) -> str:
    value = os.getenv(name, default).strip()
    return value if _HEX_COLOR.fullmatch(value) else default


@dataclass(frozen=True)
class StoreSettings:
    name: str
    description: str
    tagline: str
    logo_url: str
    primary_color: str
    background_color: str
    text_color: str
    currency: str
    currency_label: str
    bank_name: str
    bank_account_holder: str
    bank_card_number: str
    bank_iban: str
    payment_instructions: str


def get_store_settings() -> StoreSettings:
    return StoreSettings(
        name=os.getenv("STORE_NAME", "ShopPilot").strip() or "ShopPilot",
        description=os.getenv(
            "STORE_DESCRIPTION",
            "فروشگاه اینترنتی؛ ساده، سریع و مطمئن.",
        ).strip(),
        tagline=os.getenv(
            "STORE_TAGLINE",
            "انتخابی هوشمندانه برای خریدی آسان",
        ).strip(),
        logo_url=os.getenv("STORE_LOGO_URL", "").strip(),
        primary_color=_color("STORE_PRIMARY_COLOR", "#527A60"),
        background_color=_color("STORE_BACKGROUND_COLOR", "#F8F5EF"),
        text_color=_color("STORE_TEXT_COLOR", "#242925"),
        currency=os.getenv("STORE_CURRENCY", "TOMAN").strip().upper(),
        currency_label=os.getenv("STORE_CURRENCY_LABEL", "تومان").strip(),
        bank_name=os.getenv("BANK_NAME", "").strip(),
        bank_account_holder=os.getenv("BANK_ACCOUNT_HOLDER", "").strip(),
        bank_card_number=os.getenv("BANK_CARD_NUMBER", "").strip(),
        bank_iban=os.getenv("BANK_IBAN", "").strip(),
        payment_instructions=os.getenv("PAYMENT_INSTRUCTIONS", "").strip(),
    )
