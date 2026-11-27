"""Public domain facade for NovaPay Python worker."""

from __future__ import annotations

from typing import Any

from worker_py.domain._ledger_impl import (
    VALID_AUDIT_REASONS,
    InMemoryPaymentLedger,
    compute_clawback_half_down,
)

__all__ = [
    "InMemoryPaymentLedger",
    "VALID_AUDIT_REASONS",
    "compute_clawback_half_down",
    "is_strict_int",
]


def is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)
