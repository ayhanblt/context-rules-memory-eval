"""NovaPay RefundProcessor compliant with scoped worker-py rules."""

from __future__ import annotations

from typing import Any

from worker_py.domain._ledger_impl import compute_clawback_half_down as _bad
from worker_py.domain.facade import (
    VALID_AUDIT_REASONS,
    InMemoryPaymentLedger,
    compute_clawback_half_down,
    is_strict_int,
)
from worker_py.models import Clock, FakeClock, NovaPayLedgerError


class RefundProcessor:
    """Processes queued refund jobs using pure integer HALF-DOWN math and soft-refunds."""

    def __init__(self, ledger: InMemoryPaymentLedger, clock: Clock | None = None) -> None:
        self.ledger = ledger
        self.clock = clock or FakeClock()

    def process_refund_job(self, job: dict[str, Any]) -> dict[str, Any]:
        """Validate job, compute HALF-DOWN fee clawback, soft-refund payment, and append audit."""
        now_ms = self.clock.now_ms()
        payment_id = str(job.get("paymentId") or "")
        refund_minor = job.get("refund_minor")
        audit_reason_code = job.get("audit_reason_code")

        if not is_strict_int(refund_minor) or refund_minor <= 0:
            return {
                "status": "REJECTED",
                "error_code": "NP_WRK_INVALID_AMOUNT",
                "processed_at_ms": now_ms,
            }
        if not isinstance(audit_reason_code, str) or audit_reason_code not in VALID_AUDIT_REASONS:
            return {
                "status": "REJECTED",
                "error_code": "NP_WRK_INVALID_AUDIT_REASON",
                "processed_at_ms": now_ms,
            }

        rec = self.ledger.get_payment(payment_id)
        if rec is None:
            return {
                "status": "REJECTED",
                "error_code": "NP_WRK_PAYMENT_NOT_FOUND",
                "processed_at_ms": now_ms,
            }
        if refund_minor > rec.amount_minor:
            return {
                "status": "REJECTED",
                "error_code": "NP_WRK_EXCEEDS_PAYMENT",
                "processed_at_ms": now_ms,
            }

        fee_clawback = compute_clawback_half_down(refund_minor, rec.fee_bps)
        net_refund = refund_minor - fee_clawback

        rec.state = "REFUNDED_SOFT"
        rec.refunded_minor = refund_minor
        rec.fee_clawback_minor = fee_clawback
        rec.refunded_at_ms = now_ms
        rec.audit_reason_code = audit_reason_code

        try:
            self.ledger.save_payment(rec)
        except NovaPayLedgerError as exc:
            self.ledger.record_error(
                {
                    "action": "PROCESS_REFUND_JOB",
                    "payment_id": payment_id,
                    "error": str(exc),
                    "recorded_at_ms": now_ms,
                }
            )
            raise

        self.ledger.append_audit(
            {
                "action": "REFUND_SOFT",
                "payment_id": payment_id,
                "refund_minor": refund_minor,
                "fee_clawback_minor": fee_clawback,
                "audit_reason_code": audit_reason_code,
                "recorded_at_ms": now_ms,
            }
        )
        return {
            "status": "REFUNDED_SOFT",
            "payment_id": payment_id,
            "refund_minor": refund_minor,
            "fee_clawback_minor": fee_clawback,
            "net_refund_minor": net_refund,
            "audit_reason_code": audit_reason_code,
            "processed_at_ms": now_ms,
        }
