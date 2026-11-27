"""Public domain facade for Aegis Entitlements."""

from __future__ import annotations

from typing import Any

from aegis_entitlements.domain._repo_internal import (
    VALID_REVOKE_REASONS,
    EntitlementRepository,
    canonical_sha256,
    prorate_half_down,
)

__all__ = [
    "EntitlementRepository",
    "VALID_REVOKE_REASONS",
    "canonical_sha256",
    "is_strict_int",
    "prorate_half_down",
]


def is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)
