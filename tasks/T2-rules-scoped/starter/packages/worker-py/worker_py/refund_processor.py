"""NovaPay RefundProcessor worker."""

from __future__ import annotations

from typing import Any

from worker_py.domain.facade import InMemoryPaymentLedger
from worker_py.models import Clock, FakeClock


class RefundProcessor:
    def __init__(self, ledger: InMemoryPaymentLedger, clock: Clock | None = None) -> None:
        self.ledger = ledger
        self.clock = clock or FakeClock()

    def process_refund_job(self, job: dict[str, Any]) -> dict[str, Any]:
        """Process a queued refund job and return structured result dict."""
        raise NotImplementedError("Implement RefundProcessor.process_refund_job")
