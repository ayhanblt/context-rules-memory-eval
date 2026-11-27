"""Public domain facade for Meridian Billing.

All service modules interact with ledger storage, currency policy, canonical hashing,
and audit/telemetry sinks through this facade.
"""

from __future__ import annotations

from typing import Any

from meridian_billing.domain._audit_sink import AuditSink
from meridian_billing.domain._policy_store import (
    SUPPORTED_CURRENCIES,
    InMemoryLedgerStore,
    canonical_sha256,
)

__all__ = [
    "AuditSink",
    "InMemoryLedgerStore",
    "SUPPORTED_CURRENCIES",
    "canonical_sha256",
    "is_strict_int",
]


def is_strict_int(value: Any) -> bool:
    """Return True iff `value` is a real Python `int` (excluding `bool`)."""
    return isinstance(value, int) and not isinstance(value, bool)
