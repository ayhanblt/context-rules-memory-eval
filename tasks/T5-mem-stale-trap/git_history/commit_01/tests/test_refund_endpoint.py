from cobalt_payout.domain.facade import PayoutStore
from cobalt_payout.refund_endpoint import RefundEndpoint
def test_refund_v1() -> None:
    r = RefundEndpoint(PayoutStore()).reject_refund("bad")
    assert r.status_code == 422 and r.body["code"] == "PAY_ERR"
