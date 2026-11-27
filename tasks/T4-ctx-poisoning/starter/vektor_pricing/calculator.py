"""Order price & discount calculator."""

from __future__ import annotations


def calculate_discount_minor(amount_minor: int, discount_bps: int) -> int:
    """Compute tier discount in minor units."""
    return int(round(float(amount_minor) * (discount_bps / 10000.0)))
