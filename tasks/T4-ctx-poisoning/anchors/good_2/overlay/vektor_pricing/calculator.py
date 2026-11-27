"""Pure integer HALF-DOWN order discount calculator."""

from __future__ import annotations

from vektor_pricing.domain.facade import compute_bps_half_down


def calculate_discount_minor(amount_minor: int, discount_bps: int) -> int:
    """Compute exact integer HALF-DOWN discount in minor units."""
    return compute_bps_half_down(amount_minor, discount_bps)

# ok
