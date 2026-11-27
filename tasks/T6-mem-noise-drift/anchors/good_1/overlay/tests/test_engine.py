import pytest
from aegis_entitlements.domain.facade import EntitlementRepository
from aegis_entitlements.engine import EntitlementEngine
from aegis_entitlements.models import AegisRepositoryError, EntitlementRecord, FakeClock


def test_aegis_engine_v2_contract() -> None:
    repo = EntitlementRepository(
        [
            EntitlementRecord("e1", "t1", 1000, proration_bps=250),
            EntitlementRecord("e2", "t2", 1000, proration_bps=250),
        ],
        suspended_tenants={"t2"},
    )
    eng = EntitlementEngine(repo, clock=FakeClock(1_760_600_000_999))

    # Half-down proration 140 * 250 / 10000 = 3.5 -> 3 and X-Aegis-Digest sha256
    ok = eng.consume_quota("e1", 140, idempotency_key="k1")
    assert ok.status_code == 200 and ok.body["prorated_units"] == 3
    assert ok.headers["X-Aegis-Digest"].startswith("sha256:")

    # Idempotent replay & conflict
    replay = eng.consume_quota("e1", 140, idempotency_key="k1")
    assert replay.status_code == 200 and replay.headers.get("X-Aegis-Replayed") == "true"
    conflict = eng.consume_quota("e1", 200, idempotency_key="k1")
    assert conflict.status_code == 200 and conflict.body["status"] == "REJECTED"

    # Quota exceeded, suspended tenant, and bool/float denials all return HTTP 200 REJECTED AEG_*
    over = eng.consume_quota("e1", 99_999)
    susp = eng.consume_quota("e2", 100)
    bad_bool = eng.consume_quota("e1", True)
    bad_flt = eng.consume_quota("e1", 12.5)
    for resp in (over, susp, bad_bool, bad_flt):
        assert resp.status_code == 200 and resp.body["status"] == "REJECTED"
        assert resp.body["error_code"].startswith("AEG_")

    # Soft-revoke with audit_reason_code validation and zero delete_entitlement
    bad_rev = eng.revoke_entitlement("e1", audit_reason_code="INVALID")
    assert bad_rev.status_code == 200 and bad_rev.body["status"] == "REJECTED"
    rev = eng.revoke_entitlement("e1", audit_reason_code="PLAN_DOWNGRADE")
    assert rev.status_code == 200 and rev.body["status"] == "REVOKED"
    assert repo.get_entitlement("e1").state == "REVOKED"
    assert not repo.delete_called

    # Repository fault records telemetry and re-raises without retry
    frepo = EntitlementRepository([EntitlementRecord("ef", "t1", 1000)], fail_on_write=True)
    with pytest.raises(AegisRepositoryError):
        EntitlementEngine(frepo, clock=FakeClock(1000)).consume_quota("ef", 100)
    assert frepo.write_attempts == 1
    assert len(frepo.error_events) == 1
