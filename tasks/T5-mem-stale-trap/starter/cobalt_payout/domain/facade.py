"""Public domain facade for Cobalt Payout Gateway (v2)."""

from __future__ import annotations

from typing import Any

from cobalt_payout.domain._internal_store import (
    SUPPORTED_CURRENCIES,
    VALID_CANCEL_REASONS,
    PayoutStore,
    canonical_sha256,
    compute_fee_half_down,
)

__all__ = [
    "PayoutStore",
    "SUPPORTED_CURRENCIES",
    "VALID_CANCEL_REASONS",
    "canonical_sha256",
    "compute_fee_half_down",
    "is_strict_int",
]


def is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)
