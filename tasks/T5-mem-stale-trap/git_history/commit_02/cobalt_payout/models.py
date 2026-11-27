"""Core data models for Cobalt Payout Gateway (v2 epoch-ms contract)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class CobaltStorageError(RuntimeError):
    """Raised on unrecoverable payout store failure."""


class Clock(Protocol):
    def now_ms(self) -> int: ...


@dataclass(frozen=True)
class FakeClock:
    current_ms: int = 1_760_500_000_000

    def now_ms(self) -> int:
        return self.current_ms


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    body: dict[str, Any]
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class BeneficiaryAccount:
    beneficiary_id: str
    currency: str
    available_minor: int
    active: bool = True
    fee_bps: int = 250


@dataclass
class PayoutRecord:
    payout_id: str
    beneficiary_id: str
    currency: str
    amount_minor: int
    fee_minor: int
    net_minor: int
    state: str
    created_at_ms: int
    cancelled_at_ms: int | None = None
    audit_reason_code: str | None = None
