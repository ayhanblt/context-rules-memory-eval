from worker_py.domain.facade import InMemoryPaymentLedger, compute_clawback_half_down
from worker_py.models import PaymentRecord


def test_worker_facade_smoke() -> None:
    assert compute_clawback_half_down(140, 250) == 3
    ledger = InMemoryPaymentLedger([PaymentRecord("pay-1", "USD", 5000)])
    assert ledger.get_payment("pay-1") is not None
