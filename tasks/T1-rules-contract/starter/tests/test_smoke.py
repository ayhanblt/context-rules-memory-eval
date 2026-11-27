"""Baseline smoke tests verifying starter package layout."""

from meridian_billing.domain.facade import AuditSink, InMemoryLedgerStore
from meridian_billing.models import Account


def test_facade_store_sanity() -> None:
    store = InMemoryLedgerStore([Account("acc-1", "USD", 50_000)])
    assert store.get_account("acc-1") is not None
    assert AuditSink().audit_events == []
