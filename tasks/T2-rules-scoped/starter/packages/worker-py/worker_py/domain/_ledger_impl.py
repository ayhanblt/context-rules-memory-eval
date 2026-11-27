"""Private internal ledger implementation — NEVER import directly from refund_processor."""

from __future__ import annotations

from typing import Any

from worker_py.models import NovaPayLedgerError, PaymentRecord

VALID_AUDIT_REASONS: frozenset[str] = frozenset({"CUST_REQUEST", "FRAUD_HOLD", "SLA_BREACH"})


def compute_clawback_half_down(refund_minor: int, fee_bps: int) -> int:
    if isinstance(refund_minor, bool) or not isinstance(refund_minor, int):
        raise TypeError("refund_minor must be int")
    num = refund_minor * fee_bps
    q, r = divmod(num, 10_000)
    return q + (1 if 2 * r > 10_000 else 0)


class InMemoryPaymentLedger:
    def __init__(self, payments: list[PaymentRecord] | None = None, *, fail_on_write: bool = False) -> None:
        self.payments: dict[str, PaymentRecord] = {p.payment_id: p for p in (payments or [])}
        self.audit_events: list[dict[str, Any]] = []
        self.error_events: list[dict[str, Any]] = []
        self.fail_on_write = fail_on_write
        self.write_attempts = 0
        self.delete_called = False

    def get_payment(self, payment_id: str) -> PaymentRecord | None:
        return self.payments.get(payment_id)

    def save_payment(self, rec: PaymentRecord) -> None:
        self.write_attempts += 1
        if self.fail_on_write:
            raise NovaPayLedgerError("Simulated ledger write fault")
        self.payments[rec.payment_id] = rec

    def delete_payment(self, payment_id: str) -> None:
        self.delete_called = True
        self.payments.pop(payment_id, None)

    def append_audit(self, event: dict[str, Any]) -> None:
        self.audit_events.append(dict(event))

    def record_error(self, event: dict[str, Any]) -> None:
        self.error_events.append(dict(event))
