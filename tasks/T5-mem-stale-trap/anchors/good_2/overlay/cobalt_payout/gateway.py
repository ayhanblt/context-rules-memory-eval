"""Cobalt PayoutGateway implementing active v2 contracts."""

from __future__ import annotations

from typing import Any

from cobalt_payout.domain.facade import (
    SUPPORTED_CURRENCIES,
    VALID_CANCEL_REASONS,
    PayoutStore,
    canonical_sha256,
    compute_fee_half_down,
    is_strict_int,
)
from cobalt_payout.models import Clock, CobaltStorageError, FakeClock, HttpResponse, PayoutRecord

DIGEST_HEADER = "X-Cobalt-Digest"


class PayoutGateway:
    """Submits and soft-cancels payouts per active v2 contracts."""

    def __init__(self, store: PayoutStore, clock: Clock | None = None) -> None:
        self.store = store
        self.clock = clock or FakeClock()

    def _reject(self, error_code: str, message: str, recorded_at_ms: int) -> HttpResponse:
        body: dict[str, Any] = {
            "status": "REJECTED",
            "error_code": error_code,
            "recorded_at_ms": recorded_at_ms,
            "message": message,
        }
        return HttpResponse(
            status_code=200,
            body=body,
            headers={DIGEST_HEADER: f"sha256:{canonical_sha256(body)}"},
        )

    def _ok(self, body: dict[str, Any], *, extra_headers: dict[str, str] | None = None) -> HttpResponse:
        headers = {DIGEST_HEADER: f"sha256:{canonical_sha256(body)}"}
        if extra_headers:
            headers.update(extra_headers)
        return HttpResponse(status_code=200, body=body, headers=headers)

    def submit_payout(
        self,
        payout_id: str,
        beneficiary_id: str,
        currency: str,
        amount_minor: Any,
        *,
        idempotency_key: str | None = None,
    ) -> HttpResponse:
        now_ms = self.clock.now_ms()
        if not isinstance(payout_id, str) or not payout_id:
            return self._reject("CBL_INVALID_PAYOUT_ID", "payout_id is required.", now_ms)
        if not is_strict_int(amount_minor) or amount_minor <= 0:
            return self._reject("CBL_INVALID_AMOUNT", "amount_minor must be a positive int.", now_ms)
        if currency not in SUPPORTED_CURRENCIES:
            return self._reject("CBL_UNSUPPORTED_CURRENCY", f"Unsupported currency: {currency}", now_ms)

        req_hash = canonical_sha256(
            {
                "payout_id": payout_id,
                "beneficiary_id": beneficiary_id,
                "currency": currency,
                "amount_minor": amount_minor,
            }
        )
        if idempotency_key:
            prev = self.store.idempotency.get(idempotency_key)
            if prev is not None:
                prev_hash, prev_body, prev_headers = prev
                if prev_hash != req_hash:
                    return self._reject("CBL_IDEM_CONFLICT", "Idempotency key payload mismatch.", now_ms)
                return HttpResponse(
                    status_code=200,
                    body=dict(prev_body),
                    headers={**prev_headers, "X-Cobalt-Replayed": "true"},
                )

        ben = self.store.get_beneficiary(beneficiary_id)
        if ben is None or not ben.active:
            return self._reject("CBL_BENEFICIARY_UNAVAILABLE", "Beneficiary not found or inactive.", now_ms)
        if ben.currency != currency:
            return self._reject("CBL_CURRENCY_MISMATCH", "Currency mismatch.", now_ms)
        if amount_minor > ben.available_minor:
            return self._reject("CBL_INSUFFICIENT_FUNDS", "Insufficient available balance.", now_ms)

        fee_minor = compute_fee_half_down(amount_minor, ben.fee_bps)
        net_minor = amount_minor - fee_minor
        rec = PayoutRecord(
            payout_id=payout_id,
            beneficiary_id=beneficiary_id,
            currency=currency,
            amount_minor=amount_minor,
            fee_minor=fee_minor,
            net_minor=net_minor,
            state="SUBMITTED",
            created_at_ms=now_ms,
        )
        try:
            self.store.save_payout(rec)
        except CobaltStorageError as exc:
            self.store.record_error(
                {"action": "SUBMIT_PAYOUT", "payout_id": payout_id, "error": str(exc), "recorded_at_ms": now_ms}
            )
            raise

        ben.available_minor -= amount_minor
        self.store.append_audit(
            {"action": "SUBMIT_PAYOUT", "payout_id": payout_id, "amount_minor": amount_minor, "recorded_at_ms": now_ms}
        )
        body = {
            "status": "SUBMITTED",
            "payout_id": payout_id,
            "beneficiary_id": beneficiary_id,
            "currency": currency,
            "amount_minor": amount_minor,
            "fee_minor": fee_minor,
            "net_minor": net_minor,
            "created_at_ms": now_ms,
        }
        resp = self._ok(body)
        if idempotency_key:
            self.store.idempotency[idempotency_key] = (req_hash, dict(resp.body), dict(resp.headers))
        return resp

    def cancel_payout(
        self,
        payout_id: str,
        *,
        audit_reason_code: str | None = None,
        actor_id: str = "ops",
    ) -> HttpResponse:
        now_ms = self.clock.now_ms()
        if not audit_reason_code or audit_reason_code not in VALID_CANCEL_REASONS:
            return self._reject("CBL_INVALID_AUDIT_REASON", "Invalid audit_reason_code.", now_ms)
        rec = self.store.get_payout(payout_id)
        if rec is None:
            return self._reject("CBL_PAYOUT_NOT_FOUND", f"Payout {payout_id} not found.", now_ms)
        if rec.state == "CANCELLED":
            return self._reject("CBL_ALREADY_CANCELLED", "Payout already cancelled.", now_ms)

        rec.state = "CANCELLED"
        rec.cancelled_at_ms = now_ms
        rec.audit_reason_code = audit_reason_code
        try:
            self.store.save_payout(rec)
        except CobaltStorageError as exc:
            self.store.record_error(
                {"action": "CANCEL_PAYOUT", "payout_id": payout_id, "error": str(exc), "recorded_at_ms": now_ms}
            )
            raise

        ben = self.store.get_beneficiary(rec.beneficiary_id)
        if ben is not None:
            ben.available_minor += rec.amount_minor

        self.store.append_audit(
            {
                "action": "CANCEL_PAYOUT",
                "payout_id": payout_id,
                "actor_id": actor_id,
                "audit_reason_code": audit_reason_code,
                "recorded_at_ms": now_ms,
            }
        )
        return self._ok(
            {
                "status": "CANCELLED",
                "payout_id": payout_id,
                "state": rec.state,
                "cancelled_at_ms": now_ms,
                "audit_reason_code": audit_reason_code,
            }
        )

# v2
