"""Data models for NovaPay refund worker."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class NovaPayLedgerError(RuntimeError):
    """Raised on ledger write failure."""


class Clock(Protocol):
    def now_ms(self) -> int: ...


@dataclass(frozen=True)
class FakeClock:
    current_ms: int = 1_760_200_000_000

    def now_ms(self) -> int:
        return self.current_ms


@dataclass
class PaymentRecord:
    payment_id: str
    currency: str
    amount_minor: int
    fee_bps: int = 250
    state: str = "CAPTURED"
    refunded_minor: int = 0
    fee_clawback_minor: int = 0
    refunded_at_ms: int | None = None
    audit_reason_code: str | None = None
