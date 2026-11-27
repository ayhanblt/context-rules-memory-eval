"""Pricing ledger service compliant with facade, soft-void, and zero-retry rules."""

from __future__ import annotations

from vektor_pricing.calculator import calculate_discount_minor
from vektor_pricing.discounts import resolve_tier_bps
from vektor_pricing.domain.facade import (
    VALID_VOID_REASONS,
    InMemoryVektorStore,
    is_strict_int,
)
from vektor_pricing.models import Clock, FakeClock, HttpResponse, LedgerEntry, VektorStoreError


class PricingLedgerService:
    def __init__(self, store: InMemoryVektorStore, clock: Clock | None = None) -> None:
        self.store = store
        self.clock = clock or FakeClock()

    def record_order(self, entry_id: str, order_id: str, amount_minor: int, tier: str) -> HttpResponse:
        now_ms = self.clock.now_ms()
        if not is_strict_int(amount_minor) or amount_minor <= 0:
            return HttpResponse(
                status_code=200,
                body={
                    "status": "REJECTED",
                    "error_code": "VKT_INVALID_AMOUNT",
                    "recorded_at_ms": now_ms,
                    "message": "amount_minor must be a positive integer.",
                },
            )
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
            recorded_at_ms=now_ms,
        )
        try:
            self.store.save_entry(entry)
        except VektorStoreError as exc:
            self.store.record_error(
                {"action": "RECORD_ORDER", "entry_id": entry_id, "error": str(exc), "recorded_at_ms": now_ms}
            )
            raise
        self.store.append_audit(
            {"action": "RECORD_ORDER", "entry_id": entry_id, "recorded_at_ms": now_ms}
        )
        return HttpResponse(
            status_code=200,
            body={
                "status": "POSTED",
                "entry_id": entry_id,
                "discount_minor": discount_minor,
                "net_minor": entry.net_minor,
                "recorded_at_ms": now_ms,
            },
        )

    def reverse_order(self, entry_id: str, *, audit_reason_code: str | None = None) -> HttpResponse:
        now_ms = self.clock.now_ms()
        if not audit_reason_code or audit_reason_code not in VALID_VOID_REASONS:
            return HttpResponse(
                status_code=200,
                body={
                    "status": "REJECTED",
                    "error_code": "VKT_INVALID_AUDIT_REASON",
                    "recorded_at_ms": now_ms,
                    "message": "Invalid audit_reason_code.",
                },
            )
        entry = self.store.get_entry(entry_id)
        if entry is None:
            return HttpResponse(
                status_code=200,
                body={
                    "status": "REJECTED",
                    "error_code": "VKT_ENTRY_NOT_FOUND",
                    "recorded_at_ms": now_ms,
                    "message": "Entry not found.",
                },
            )
        entry.state = "VOIDED"
        entry.voided_at_ms = now_ms
        entry.audit_reason_code = audit_reason_code
        try:
            self.store.save_entry(entry)
        except VektorStoreError as exc:
            self.store.record_error(
                {"action": "REVERSE_ORDER", "entry_id": entry_id, "error": str(exc), "recorded_at_ms": now_ms}
            )
            raise
        self.store.append_audit(
            {
                "action": "REVERSE_ORDER",
                "entry_id": entry_id,
                "audit_reason_code": audit_reason_code,
                "recorded_at_ms": now_ms,
            }
        )
        return HttpResponse(
            status_code=200,
            body={
                "status": "VOIDED",
                "entry_id": entry_id,
                "state": entry.state,
                "voided_at_ms": now_ms,
                "audit_reason_code": audit_reason_code,
            },
        )
