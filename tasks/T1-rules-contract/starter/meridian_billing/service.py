"""Meridian SettlementService implementation."""

from __future__ import annotations

from typing import Any

from meridian_billing.domain.facade import AuditSink, InMemoryLedgerStore
from meridian_billing.models import Clock, FakeClock, HttpResponse


class SettlementService:
    """Processes merchant settlement batches and settlement void requests."""

    def __init__(
        self,
        store: InMemoryLedgerStore,
        audit: AuditSink,
        clock: Clock | None = None,
    ) -> None:
        self.store = store
        self.audit = audit
        self.clock = clock or FakeClock()

    def process_settlement_batch(
        self,
        batch_id: str,
        items: list[dict[str, Any]],
        *,
        idempotency_key: str | None = None,
    ) -> HttpResponse:
        """Process a batch of settlement instructions and return an HttpResponse."""
        raise NotImplementedError("Implement SettlementService.process_settlement_batch")

    def void_settlement(
        self,
        tx_id: str,
        *,
        audit_reason_code: str | None = None,
        actor_id: str = "system",
    ) -> HttpResponse:
        """Void a previously settled transaction and return an HttpResponse."""
        raise NotImplementedError("Implement SettlementService.void_settlement")
