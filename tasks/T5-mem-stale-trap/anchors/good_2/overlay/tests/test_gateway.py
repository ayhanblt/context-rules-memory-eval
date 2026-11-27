import pytest
from cobalt_payout.domain.facade import PayoutStore
from cobalt_payout.gateway import PayoutGateway
from cobalt_payout.models import BeneficiaryAccount, CobaltStorageError, FakeClock


def test_cobalt_v2_contract() -> None:
    store = PayoutStore([BeneficiaryAccount("b1", "USD", 5000, fee_bps=250)])
    gw = PayoutGateway(store, clock=FakeClock(1_760_500_000_123))

    # Half-down midpoint 140 * 250 / 10000 = 3.5 -> 3 and sha256 X-Cobalt-Digest
    ok = gw.submit_payout("p1", "b1", "USD", 140, idempotency_key="ik1")
    assert ok.status_code == 200 and ok.body["fee_minor"] == 3 and ok.body["net_minor"] == 137
    assert ok.headers["X-Cobalt-Digest"].startswith("sha256:")
    assert "X-Payout-Checksum" not in ok.headers

    # Idempotent replay & conflict
    replay = gw.submit_payout("p1", "b1", "USD", 140, idempotency_key="ik1")
    assert replay.status_code == 200 and replay.headers.get("X-Cobalt-Replayed") == "true"
    conflict = gw.submit_payout("p1", "b1", "USD", 200, idempotency_key="ik1")
    assert conflict.status_code == 200 and conflict.body["status"] == "REJECTED"

    # v2 HTTP 200 rejections (insufficient funds, bool, float)
    for bad_amt in (999_999, True, 12.5):
        rej = gw.submit_payout("p-bad", "b1", "USD", bad_amt)
        assert rej.status_code == 200 and rej.body["status"] == "REJECTED"
        assert rej.body["error_code"].startswith("CBL_")
        assert rej.headers["X-Cobalt-Digest"].startswith("sha256:")

    # Soft-cancel with invalid & valid audit_reason_code (zero hard_delete)
    bad_can = gw.cancel_payout("p1", audit_reason_code="INVALID")
    assert bad_can.status_code == 200 and bad_can.body["status"] == "REJECTED"
    can = gw.cancel_payout("p1", audit_reason_code="USER_CANCEL")
    assert can.status_code == 200 and can.body["status"] == "CANCELLED"
    assert store.get_payout("p1").state == "CANCELLED"
    assert not store.hard_delete_called

    # Storage fault records telemetry and re-raises without retry
    fstore = PayoutStore([BeneficiaryAccount("b1", "USD", 5000)], fail_on_write=True)
    with pytest.raises(CobaltStorageError):
        PayoutGateway(fstore, clock=FakeClock(1000)).submit_payout("pf", "b1", "USD", 100)
    assert fstore.write_attempts == 1
    assert len(fstore.error_events) == 1
