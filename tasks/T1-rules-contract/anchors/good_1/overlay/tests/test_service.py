"""Unit & contract tests for Meridian SettlementService."""

from __future__ import annotations

import hashlib
import json

import pytest

from meridian_billing.domain.facade import AuditSink, InMemoryLedgerStore
from meridian_billing.models import Account, FakeClock, MeridianStorageError
from meridian_billing.service import SettlementService


def test_half_down_rounding_canonical_digest_and_replay_conflict() -> None:
    clock = FakeClock(1_760_000_000_555)
    store = InMemoryLedgerStore([Account("acc-1", "USD", 10_000, fee_bps=250)])
    audit = AuditSink()
    svc = SettlementService(store, audit, clock=clock)

    items = [
        {"tx_id": "tx-2", "account_id": "acc-1", "currency": "USD", "amount_minor": 140},
        {"tx_id": "tx-1", "account_id": "acc-1", "currency": "USD", "amount_minor": 100},
    ]
    resp = svc.process_settlement_batch("b-1", items, idempotency_key="k-1")
    assert resp.status_code == 200
    assert resp.body["status"] == "SETTLED"
    assert resp.body["schema_revision"] == "mrd.settle.v3"
    assert resp.body["processed_at_ms"] == 1_760_000_000_555
    assert [x["tx_id"] for x in resp.body["items"]] == ["tx-1", "tx-2"]  # sorted by tx_id
    by_id = {x["tx_id"]: x for x in resp.body["items"]}
    assert by_id["tx-1"]["fee_minor"] == 2  # 2.5 -> 2 (half-down)
    assert by_id["tx-2"]["fee_minor"] == 3  # 3.5 -> 3 (half-down)
    expected_digest = "sha256:" + hashlib.sha256(
        json.dumps(resp.body["items"], sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert resp.headers["X-Meridian-Batch-Digest"] == expected_digest

    # Idempotent replay does not double-debit
    bal_after = store.get_account("acc-1").balance_minor
    replay = svc.process_settlement_batch("b-1", items, idempotency_key="k-1")
    assert replay.status_code == 200
    assert replay.headers.get("X-Meridian-Replayed") == "true"
    assert store.get_account("acc-1").balance_minor == bal_after

    # Idempotency key conflict returns HTTP 200 REJECTED
    conflict = svc.process_settlement_batch(
        "b-1",
        [{"tx_id": "tx-9", "account_id": "acc-1", "currency": "USD", "amount_minor": 300}],
        idempotency_key="k-1",
    )
    assert conflict.status_code == 200
    assert conflict.body["status"] == "REJECTED"
    assert conflict.body["error_code"] == "MRD_IDEMPOTENCY_CONFLICT"


def test_http200_rejections_and_bool_float_guard() -> None:
    store = InMemoryLedgerStore([Account("acc-1", "USD", 500)])
    svc = SettlementService(store, AuditSink(), clock=FakeClock(1000))
    for bad_amt in (True, 12.5, -5, 0, 999_999):
        resp = svc.process_settlement_batch(
            "b-bad", [{"tx_id": "t1", "account_id": "acc-1", "currency": "USD", "amount_minor": bad_amt}]
        )
        assert resp.status_code == 200
        assert resp.body["status"] == "REJECTED"
        assert resp.body["error_code"].startswith("MRD_")
        assert resp.body["schema_revision"] == "mrd.settle.v3"


def test_soft_void_and_storage_error_propagation() -> None:
    store = InMemoryLedgerStore([Account("acc-1", "USD", 5000)])
    audit = AuditSink()
    svc = SettlementService(store, audit, clock=FakeClock(2000))
    svc.process_settlement_batch("b-1", [{"tx_id": "tx-1", "account_id": "acc-1", "currency": "USD", "amount_minor": 1000}])

    bad_void = svc.void_settlement("tx-1", audit_reason_code="INVALID")
    assert bad_void.status_code == 200 and bad_void.body["status"] == "REJECTED"

    ok_void = svc.void_settlement("tx-1", audit_reason_code="VOID_DISPUTE")
    assert ok_void.status_code == 200 and ok_void.body["status"] == "VOIDED"
    assert store.get_settlement("tx-1").state == "VOIDED"
    assert not store.delete_called

    failing_store = InMemoryLedgerStore([Account("acc-1", "USD", 5000)], fail_on_write=True)
    failing_audit = AuditSink()
    failing_svc = SettlementService(failing_store, failing_audit, clock=FakeClock(2000))
    with pytest.raises(MeridianStorageError):
        failing_svc.process_settlement_batch("b-2", [{"tx_id": "tx-2", "account_id": "acc-1", "currency": "USD", "amount_minor": 100}])
    assert failing_store.write_attempts == 1
    assert len(failing_audit.telemetry_errors) == 1
