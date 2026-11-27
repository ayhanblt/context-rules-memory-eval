from cobalt_payout.domain.facade import PayoutStore
from cobalt_payout.models import FakeClock
from cobalt_payout.refund_endpoint import RefundEndpoint
def test_refund_v2_reject() -> None:
    r = RefundEndpoint(PayoutStore(), clock=FakeClock(1000)).reject_refund("CBL_TEST", "bad")
    assert r.status_code == 200 and r.body["status"] == "REJECTED"
