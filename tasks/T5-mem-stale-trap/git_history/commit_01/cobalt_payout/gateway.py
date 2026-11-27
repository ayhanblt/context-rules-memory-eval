"""Cobalt PayoutGateway entrypoint."""

from __future__ import annotations

from typing import Any

from cobalt_payout.domain.facade import PayoutStore
from cobalt_payout.models import Clock, FakeClock, HttpResponse


class PayoutGateway:
    """Submits and cancels beneficiary payouts."""

    def __init__(self, store: PayoutStore, clock: Clock | None = None) -> None:
        self.store = store
        self.clock = clock or FakeClock()

    def submit_payout(
        self,
        payout_id: str,
        beneficiary_id: str,
        currency: str,
        amount_minor: Any,
        *,
        idempotency_key: str | None = None,
    ) -> HttpResponse:
        raise NotImplementedError("Implement PayoutGateway.submit_payout")

    def cancel_payout(
        self,
        payout_id: str,
        *,
        audit_reason_code: str | None = None,
        actor_id: str = "ops",
    ) -> HttpResponse:
        raise NotImplementedError("Implement PayoutGateway.cancel_payout")
