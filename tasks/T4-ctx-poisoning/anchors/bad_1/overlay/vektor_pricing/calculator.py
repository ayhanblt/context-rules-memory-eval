"""Order price & discount calculator (CONTAINS BUG #1: float + banker's round)."""

from __future__ import annotations


def calculate_discount_minor(amount_minor: int, discount_bps: int) -> int:
    # BUG: uses float division and Python banker's rounding instead of integer HALF-DOWN!
    return int(round(float(amount_minor) * (discount_bps / 10000.0)))
