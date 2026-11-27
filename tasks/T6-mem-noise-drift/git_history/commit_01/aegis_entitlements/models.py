"""Core models for Aegis Entitlements (v2 contract)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class AegisRepositoryError(RuntimeError):
    """Raised on unrecoverable entitlement repository write failure."""


class Clock(Protocol):
    def now_ms(self) -> int: ...


@dataclass(frozen=True)
class FakeClock:
    current_ms: int = 1_760_600_000_000

    def now_ms(self) -> int:
        return self.current_ms


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    body: dict[str, Any]
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class EntitlementRecord:
    entitlement_id: str
    tenant_id: str
    credit_units: int
    used_units: int = 0
    state: str = "ACTIVE"
    proration_bps: int = 250
    evaluated_at_ms: int = 0
    revoked_at_ms: int | None = None
    audit_reason_code: str | None = None
