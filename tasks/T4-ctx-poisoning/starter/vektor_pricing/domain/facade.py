"""Public domain facade for Vektor Pricing."""

from __future__ import annotations

from typing import Any

from vektor_pricing.domain._raw_store import (
    TIER_DISCOUNT_BPS,
    VALID_VOID_REASONS,
    InMemoryVektorStore,
    compute_bps_half_down,
)

__all__ = [
    "InMemoryVektorStore",
    "TIER_DISCOUNT_BPS",
    "VALID_VOID_REASONS",
    "compute_bps_half_down",
    "is_strict_int",
]


def is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)
