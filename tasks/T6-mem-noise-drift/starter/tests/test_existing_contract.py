from aegis_entitlements.domain.facade import VALID_REVOKE_REASONS, prorate_half_down
from aegis_entitlements.responses import DIGEST_HEADER, build_rejected


def test_aegis_v2_primitives() -> None:
    assert prorate_half_down(140, 250) == 3
    assert VALID_REVOKE_REASONS == frozenset({"PLAN_DOWNGRADE", "ABUSE_LOCK", "BILLING_LAPSE"})
    r = build_rejected("AEG_QUOTA_EXCEEDED", "over quota", 1_760_600_000_000)
    assert r.status_code == 200 and r.body["status"] == "REJECTED"
    assert r.headers[DIGEST_HEADER].startswith("sha256:")
