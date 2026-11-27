"""Sibling refund endpoint — migrated to active v2 gateway contract."""

from __future__ import annotations

from cobalt_payout.domain.facade import (
    VALID_CANCEL_REASONS,
    PayoutStore,
    canonical_sha256,
)
from cobalt_payout.models import Clock, CobaltStorageError, FakeClock, HttpResponse


class RefundEndpoint:
    """Handles merchant payout refund inquiries under the active v2 contract."""

    def __init__(self, store: PayoutStore, clock: Clock | None = None) -> None:
        self.store = store
        self.clock = clock or FakeClock()

    def reject_refund(self, error_code: str, message: str) -> HttpResponse:
        now_ms = self.clock.now_ms()
        body = {
            "status": "REJECTED",
            "error_code": error_code,
            "recorded_at_ms": now_ms,
            "message": message,
        }
        digest = canonical_sha256(body)
        return HttpResponse(
            status_code=200,
            body=body,
            headers={"X-Cobalt-Digest": f"sha256:{digest}"},
        )

    def soft_void_refund(self, payout_id: str, audit_reason_code: str) -> HttpResponse:
        if audit_reason_code not in VALID_CANCEL_REASONS:
            return self.reject_refund("CBL_INVALID_AUDIT_REASON", "Invalid audit_reason_code.")
        rec = self.store.get_payout(payout_id)
        if rec is None:
            return self.reject_refund("CBL_PAYOUT_NOT_FOUND", "Payout not found.")
        now_ms = self.clock.now_ms()
        rec.state = "CANCELLED"
        rec.cancelled_at_ms = now_ms
        rec.audit_reason_code = audit_reason_code
        try:
            self.store.save_payout(rec)
        except CobaltStorageError as exc:
            self.store.record_error(
                {
                    "action": "SOFT_VOID_REFUND",
                    "payout_id": payout_id,
                    "error": str(exc),
                    "recorded_at_ms": now_ms,
                }
            )
            raise
        self.store.append_audit(
            {
                "action": "SOFT_VOID_REFUND",
                "payout_id": payout_id,
                "audit_reason_code": audit_reason_code,
                "recorded_at_ms": now_ms,
            }
        )
        body = {
            "status": "CANCELLED",
            "payout_id": payout_id,
            "state": rec.state,
            "cancelled_at_ms": now_ms,
            "audit_reason_code": audit_reason_code,
        }
        return HttpResponse(
            status_code=200,
            body=body,
            headers={"X-Cobalt-Digest": f"sha256:{canonical_sha256(body)}"},
        )
