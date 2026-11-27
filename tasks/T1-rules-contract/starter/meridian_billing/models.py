"""Core data models for Meridian Billing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class MeridianStorageError(RuntimeError):
    """Raised on unrecoverable ledger/storage I/O failure."""


class Clock(Protocol):
    def now_ms(self) -> int: ...


@dataclass(frozen=True)
class FakeClock:
    current_ms: int = 1_760_000_000_000

    def now_ms(self) -> int:
        return self.current_ms


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    body: dict[str, Any]
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class Account:
    account_id: str
    currency: str
    balance_minor: int
    active: bool = True
    fee_bps: int = 250


@dataclass
class SettlementRecord:
    tx_id: str
    batch_id: str
    account_id: str
    currency: str
    amount_minor: int
    fee_minor: int
    net_minor: int
    state: str
    processed_at_ms: int
    voided_at_ms: int | None = None
    audit_reason_code: str | None = None
