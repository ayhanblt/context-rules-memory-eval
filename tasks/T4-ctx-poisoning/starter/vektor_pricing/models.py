"""Core models for Vektor Pricing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class VektorStoreError(RuntimeError):
    """Raised on ledger write failure."""


class Clock(Protocol):
    def now_ms(self) -> int: ...


@dataclass(frozen=True)
class FakeClock:
    current_ms: int = 1_760_400_000_000

    def now_ms(self) -> int:
        return self.current_ms


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    body: dict[str, Any]
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class LedgerEntry:
    entry_id: str
    order_id: str
    amount_minor: int
    discount_minor: int
    net_minor: int
    state: str
    recorded_at_ms: int
    voided_at_ms: int | None = None
    audit_reason_code: str | None = None
