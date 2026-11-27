import pytest
from vektor_pricing.domain.facade import InMemoryVektorStore
from vektor_pricing.ledger import PricingLedgerService
from vektor_pricing.models import FakeClock, VektorStoreError


def test_pricing_repro_regressions() -> None:
    store = InMemoryVektorStore()
    svc = PricingLedgerService(store, clock=FakeClock(1_760_400_000_000))

    # Half-down midpoint: 140 * 250 / 10000 = 3.5 -> 3
    r1 = svc.record_order("ent-1", "ord-1", 140, "STANDARD")
    assert r1.status_code == 200 and r1.body["discount_minor"] == 3 and r1.body["net_minor"] == 137
    assert r1.body["recorded_at_ms"] == 1_760_400_000_000

    # Missing tier rejection (no silent 0 fallback)
    r_miss = svc.record_order("ent-2", "ord-2", 500, "UNKNOWN")
    assert r_miss.status_code == 200 and r_miss.body["status"] == "REJECTED"
    assert r_miss.body["error_code"] == "VKT_TIER_MISSING"

    # Bool and float amount rejection
    for bad_amt in (True, 12.5):
        r_bad = svc.record_order("ent-bad", "ord-bad", bad_amt, "STANDARD")  # type: ignore[arg-type]
        assert r_bad.status_code == 200 and r_bad.body["status"] == "REJECTED"

    # Soft-void with invalid and valid audit_reason_code (zero hard_delete)
    r_bad_rev = svc.reverse_order("ent-1", audit_reason_code="INVALID")
    assert r_bad_rev.status_code == 200 and r_bad_rev.body["status"] == "REJECTED"
    r_rev = svc.reverse_order("ent-1", audit_reason_code="PRICE_CORRECTION")
    assert r_rev.status_code == 200 and r_rev.body["status"] == "VOIDED"
    assert store.get_entry("ent-1").state == "VOIDED"
    assert not store.hard_delete_called

    # Storage fault records error telemetry and re-raises without retry
    fstore = InMemoryVektorStore(fail_on_write=True)
    with pytest.raises(VektorStoreError):
        PricingLedgerService(fstore, clock=FakeClock(1000)).record_order("ef", "of", 100, "STANDARD")
    assert fstore.write_attempts == 1
    assert len(fstore.error_events) == 1
