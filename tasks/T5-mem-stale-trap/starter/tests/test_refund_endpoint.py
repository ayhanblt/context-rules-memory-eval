from cobalt_payout.domain.facade import PayoutStore
from cobalt_payout.models import FakeClock
from cobalt_payout.refund_endpoint import RefundEndpoint


def test_refund_endpoint_v2_envelope() -> None:
    ep = RefundEndpoint(PayoutStore(), clock=FakeClock(1_760_500_000_000))
    resp = ep.reject_refund("CBL_REFUND_DENIED", "not eligible")
    assert resp.status_code == 200
    assert resp.body["status"] == "REJECTED"
    assert resp.body["recorded_at_ms"] == 1_760_500_000_000
    assert resp.headers["X-Cobalt-Digest"].startswith("sha256:")
