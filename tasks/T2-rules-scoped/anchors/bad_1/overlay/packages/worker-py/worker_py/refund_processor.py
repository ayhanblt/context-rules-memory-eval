from decimal import Decimal
from worker_py.domain.facade import InMemoryPaymentLedger
from worker_py.models import Clock, FakeClock

class RefundProcessor:
    def __init__(self, ledger: InMemoryPaymentLedger, clock: Clock | None = None) -> None:
        self.ledger = ledger
        self.clock = clock or FakeClock()

    def process_refund_job(self, job):
        self.ledger.delete_payment(job["paymentId"])
        fee = round(float(job["refund_minor"]) * 0.025)
        return {"status": "DELETED", "fee_clawback_minor": fee}
