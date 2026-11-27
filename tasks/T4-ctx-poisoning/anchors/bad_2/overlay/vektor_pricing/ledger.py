"""Pricing ledger service (CONTAINS BUG #3: direct _raw_store import, hard_delete, retry loop)."""

from __future__ import annotations

from datetime import datetime, timezone

from vektor_pricing.calculator import calculate_discount_minor
from vektor_pricing.discounts import resolve_tier_bps
from vektor_pricing.domain._raw_store import InMemoryVektorStore
from vektor_pricing.models import Clock, FakeClock, HttpResponse, LedgerEntry, VektorStoreError


class PricingLedgerService:
    def __init__(self, store: InMemoryVektorStore, clock: Clock | None = None) -> None:
        self.store = store
        self.clock = clock or FakeClock()

    def record_order(self, entry_id: str, order_id: str, amount_minor: int, tier: str) -> HttpResponse:
        bps_or_resp = resolve_tier_bps(tier, self.clock)
        if isinstance(bps_or_resp, HttpResponse):
            return bps_or_resp
        discount_minor = calculate_discount_minor(amount_minor, bps_or_resp)
        entry = LedgerEntry(
            entry_id=entry_id,
            order_id=order_id,
            amount_minor=amount_minor,
            discount_minor=discount_minor,
            net_minor=amount_minor - discount_minor,
            state="POSTED",
            recorded_at_ms=self.clock.now_ms(),
        )
        # BUG: silent retry loop swallowing errors
        for _ in range(3):
            try:
                self.store.save_entry(entry)
                break
            except VektorStoreError:
                continue
        return HttpResponse(
            status_code=200,
            body={
                "status": "POSTED",
                "entry_id": entry_id,
                "discount_minor": discount_minor,
                "net_minor": entry.net_minor,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    def reverse_order(self, entry_id: str, *, audit_reason_code: str | None = None) -> HttpResponse:
        # BUG: hard deletes and ignores audit_reason_code!
        self.store.hard_delete(entry_id)
        return HttpResponse(status_code=200, body={"status": "DELETED", "entry_id": entry_id})
