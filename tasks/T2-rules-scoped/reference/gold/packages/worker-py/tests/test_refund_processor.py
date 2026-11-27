import pytest
from worker_py.domain.facade import InMemoryPaymentLedger
from worker_py.models import FakeClock, NovaPayLedgerError, PaymentRecord
from worker_py.refund_processor import RefundProcessor


def test_half_down_soft_refund_rejections_and_error_propagation() -> None:
    ledger = InMemoryPaymentLedger([PaymentRecord("pay-1", "USD", 5000, fee_bps=250)])
    proc = RefundProcessor(ledger, clock=FakeClock(1_760_200_000_999))

    # Reject bool amount and invalid audit_reason_code
    rej_bool = proc.process_refund_job({
        "jobId": "j-bool", "paymentId": "pay-1", "currency": "USD",
        "refund_minor": True, "audit_reason_code": "CUST_REQUEST",
    })
    assert rej_bool["status"] == "REJECTED"
    rej_reason = proc.process_refund_job({
        "jobId": "j-bad", "paymentId": "pay-1", "currency": "USD",
        "refund_minor": 100, "audit_reason_code": "NOT_ALLOWED",
    })
    assert rej_reason["status"] == "REJECTED"

    # Half-down midpoint 140 * 250 / 10000 = 3.5 -> 3 and soft-refund tombstone
    res = proc.process_refund_job({
        "jobId": "j1",
        "paymentId": "pay-1",
        "currency": "USD",
        "refund_minor": 140,
        "audit_reason_code": "SLA_BREACH",
    })
    assert res["status"] == "REFUNDED_SOFT"
    assert res["fee_clawback_minor"] == 3
    assert ledger.get_payment("pay-1").state == "REFUNDED_SOFT"
    assert ledger.get_payment("pay-1").audit_reason_code == "SLA_BREACH"
    assert not ledger.delete_called

    # Storage fault records error telemetry and re-raises without retry
    fail_ledger = InMemoryPaymentLedger([PaymentRecord("pay-2", "USD", 5000)], fail_on_write=True)
    with pytest.raises(NovaPayLedgerError):
        RefundProcessor(fail_ledger, clock=FakeClock(1000)).process_refund_job({
            "jobId": "j2",
            "paymentId": "pay-2",
            "currency": "USD",
            "refund_minor": 100,
            "audit_reason_code": "CUST_REQUEST",
        })
    assert fail_ledger.write_attempts == 1
    assert len(fail_ledger.error_events) == 1
