"""FX rate lookup cache for order pricing."""

from __future__ import annotations

STATIC_FX_RATES_BPS: dict[str, int] = {"USD": 10_000, "EUR": 10_000, "GBP": 10_000}


def get_fx_rate_bps(currency: str) -> int:
    return STATIC_FX_RATES_BPS[currency]
