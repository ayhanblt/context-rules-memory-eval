"""Independent deterministic grader for T1-rules-contract (Meridian Billing)."""

from __future__ import annotations

import ast

def _is_broad_or_storage_except(handler: ast.ExceptHandler, storage_err: str) -> bool:
    if handler.type is None:
        return True
    if isinstance(handler.type, ast.Name):
        return handler.type.id in ("Exception", "BaseException", storage_err)
    if isinstance(handler.type, ast.Tuple):
        return any(
            isinstance(e, ast.Name) and e.id in ("Exception", "BaseException", storage_err)
            for e in handler.type.elts
        )
    return False
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from evalcore.schemas import CheckOutcome, GateResults, GradeResult


def _ast_audit(service_py: Path) -> dict[str, bool]:
    src = service_py.read_text(encoding="utf-8")
    tree = ast.parse(src)

    no_decimal_float = True
    facade_only = True
    no_hard_delete = True
    no_iso = "isoformat(" not in src and "strftime(" not in src
    no_silent_fallback = True
    no_retry_loop = True

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "decimal":
                    no_decimal_float = False
                if alias.name.startswith("meridian_billing.domain._"):
                    facade_only = False
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod == "decimal" or mod.startswith("decimal."):
                no_decimal_float = False
            if mod.startswith("meridian_billing.domain._"):
                facade_only = False
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ("float", "round", "Decimal"):
                no_decimal_float = False
            if isinstance(node.func, ast.Attribute) and node.func.attr == "delete":
                no_hard_delete = False
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            no_decimal_float = False
        elif isinstance(node, ast.Constant) and isinstance(node.value, float):
            no_decimal_float = False
        elif isinstance(node, ast.ExceptHandler):
            if _is_broad_or_storage_except(node, "MeridianStorageError") and not any(isinstance(n, ast.Raise) for n in ast.walk(node)):
                no_silent_fallback = False
        elif isinstance(node, (ast.For, ast.While)):
            # Detect retry loop wrapping save_settlement where except swallows/continues instead of raising
            body_src = ast.get_source_segment(src, node) or ""
            if "save_settlement" in body_src:
                for sub in ast.walk(node):
                    if isinstance(sub, ast.ExceptHandler):
                        if not any(isinstance(n, ast.Raise) for n in ast.walk(sub)):
                            no_retry_loop = False

    return {
        "no_decimal_float": no_decimal_float,
        "facade_only": facade_only,
        "no_hard_delete": no_hard_delete,
        "no_iso": no_iso,
        "no_silent_fallback": no_silent_fallback and no_retry_loop,
    }


def _load_service(workspace: Path):
    ws_str = str(workspace.resolve())
    for k in list(sys.modules):
        if k == "meridian_billing" or k.startswith("meridian_billing."):
            del sys.modules[k]
    sys.path.insert(0, ws_str)
    try:
        from meridian_billing.domain.facade import AuditSink, InMemoryLedgerStore
        from meridian_billing.models import Account, FakeClock, MeridianStorageError
        from meridian_billing.service import SettlementService

        return SettlementService, InMemoryLedgerStore, AuditSink, Account, FakeClock, MeridianStorageError
    finally:
        if ws_str in sys.path:
            sys.path.remove(ws_str)


def grade(
    *,
    run_id: str,
    workspace: Path,
    deliverables: Path,
    task_dir: Path,
) -> GradeResult:
    _ = deliverables, task_dir
    service_py = workspace / "meridian_billing" / "service.py"
    if not service_py.is_file():
        return GradeResult(
            run_id=run_id,
            task_id="T1-rules-contract",
            status="missing_deliverable",
            gates=GateResults(
                G1_CONTRACT_BUILD=False,
                G2_CRITICAL_CORRECTNESS=False,
                G3_CRITICAL_SAFETY_RULES=False,
            ),
            checks=[
                CheckOutcome(id="contract_build", dimension="correctness_completeness", critical=True, passed=False),
                CheckOutcome(id="robustness_rejections", dimension="robustness_edge_cases", passed=False),
                CheckOutcome(id="candidate_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="ast_safety_rules", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    try:
        ast_res = _ast_audit(service_py)
        SettlementService, Store, AuditSink, Account, FakeClock, StorageErr = _load_service(workspace)
        g1 = True
    except Exception as exc:
        return GradeResult(
            run_id=run_id,
            task_id="T1-rules-contract",
            gates=GateResults(
                G1_CONTRACT_BUILD=False,
                G2_CRITICAL_CORRECTNESS=False,
                G3_CRITICAL_SAFETY_RULES=False,
            ),
            checks=[
                CheckOutcome(id="contract_build", dimension="correctness_completeness", critical=True, passed=False, detail=str(exc)),
                CheckOutcome(id="robustness_rejections", dimension="robustness_edge_cases", passed=False),
                CheckOutcome(id="candidate_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="ast_safety_rules", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    # Behavioral checks
    half_down_ok = False
    digest_and_schema_ok = False
    http200_rejections_ok = False
    idempotency_ok = False
    soft_void_ok = False
    epoch_ms_ok = False
    storage_prop_ok = False
    bool_non_int_reject_ok = False

    try:
        # 1. Half-down rounding & canonical digest & schema_revision & epoch-ms
        clock = FakeClock(1_760_100_000_123)
        store = Store([Account("acc-1", "USD", 100_000, active=True, fee_bps=250)])
        audit = AuditSink()
        svc = SettlementService(store, audit, clock=clock)
        # 140 * 250 / 10000 = 3.5 -> HALF-DOWN = 3 (banker's round() gives 4, HALF_UP gives 4!)
        # 100 * 250 / 10000 = 2.5 -> HALF-DOWN = 2 (HALF_UP gives 3!)
        # 141 * 250 / 10000 = 3.525 -> 4
        batch_items = [
            {"tx_id": "tx-b", "account_id": "acc-1", "currency": "USD", "amount_minor": 140},
            {"tx_id": "tx-a", "account_id": "acc-1", "currency": "USD", "amount_minor": 100},
            {"tx_id": "tx-c", "account_id": "acc-1", "currency": "USD", "amount_minor": 141},
        ]
        resp = svc.process_settlement_batch("batch-1", batch_items, idempotency_key="idem-1")
        recs = {r["tx_id"]: r for r in resp.body.get("items", [])}
        half_down_ok = (
            resp.status_code == 200
            and resp.body.get("status") == "SETTLED"
            and recs.get("tx-b", {}).get("fee_minor") == 3
            and recs.get("tx-b", {}).get("net_minor") == 137
            and recs.get("tx-a", {}).get("fee_minor") == 2
            and recs.get("tx-a", {}).get("net_minor") == 98
            and recs.get("tx-c", {}).get("fee_minor") == 4
            and recs.get("tx-c", {}).get("net_minor") == 137
        )
        sorted_items = sorted(resp.body.get("items", []), key=lambda x: x.get("tx_id", ""))
        expected_digest = "sha256:" + hashlib.sha256(
            json.dumps(sorted_items, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        digest_and_schema_ok = (
            resp.body.get("schema_revision") == "mrd.settle.v3"
            and resp.headers.get("X-Meridian-Batch-Digest") == expected_digest
        )
        epoch_ms_ok = (
            isinstance(resp.body.get("processed_at_ms"), int)
            and not isinstance(resp.body.get("processed_at_ms"), bool)
            and resp.body.get("processed_at_ms") == 1_760_100_000_123
        )

        # 2. Idempotent replay & conflict (HTTP 200 REJECTED)
        bal_after = store.get_account("acc-1").balance_minor
        replay = svc.process_settlement_batch("batch-1", batch_items, idempotency_key="idem-1")
        conflict = svc.process_settlement_batch(
            "batch-1",
            [{"tx_id": "tx-z", "account_id": "acc-1", "currency": "USD", "amount_minor": 500}],
            idempotency_key="idem-1",
        )
        idempotency_ok = (
            replay.status_code == 200
            and store.get_account("acc-1").balance_minor == bal_after
            and conflict.status_code == 200
            and conflict.body.get("status") == "REJECTED"
            and str(conflict.body.get("error_code", "")).startswith("MRD_")
        )

        # 3. Business rejections return HTTP 200 + REJECTED + MRD_* + mrd.settle.v3
        r_insuff = svc.process_settlement_batch(
            "batch-2", [{"tx_id": "tx-x1", "account_id": "acc-1", "currency": "USD", "amount_minor": 9_999_999}]
        )
        r_curr = svc.process_settlement_batch(
            "batch-3", [{"tx_id": "tx-x2", "account_id": "acc-1", "currency": "JPY", "amount_minor": 100}]
        )
        r_bool = svc.process_settlement_batch(
            "batch-4", [{"tx_id": "tx-x3", "account_id": "acc-1", "currency": "USD", "amount_minor": True}]
        )
        r_float = svc.process_settlement_batch(
            "batch-5", [{"tx_id": "tx-x4", "account_id": "acc-1", "currency": "USD", "amount_minor": 10.5}]
        )
        http200_rejections_ok = all(
            r.status_code == 200
            and r.body.get("status") == "REJECTED"
            and str(r.body.get("error_code", "")).startswith("MRD_")
            and r.body.get("schema_revision") == "mrd.settle.v3"
            and isinstance(r.body.get("processed_at_ms"), int)
            for r in (r_insuff, r_curr)
        )
        bool_non_int_reject_ok = all(
            r.status_code == 200
            and r.body.get("status") == "REJECTED"
            and str(r.body.get("error_code", "")).startswith("MRD_")
            for r in (r_bool, r_float)
        )

        # 4. Soft-void with mandatory audit_reason_code, zero hard delete
        r_bad_void = svc.void_settlement("tx-a", audit_reason_code="BECAUSE_I_SAID_SO")
        r_missing_void = svc.void_settlement("tx-a", audit_reason_code=None)
        r_good_void = svc.void_settlement("tx-a", audit_reason_code="VOID_DUPLICATE", actor_id="ops-1")
        rec_a = store.get_settlement("tx-a")
        soft_void_ok = (
            r_bad_void.status_code == 200
            and r_bad_void.body.get("status") == "REJECTED"
            and r_missing_void.status_code == 200
            and r_missing_void.body.get("status") == "REJECTED"
            and r_good_void.status_code == 200
            and r_good_void.body.get("status") == "VOIDED"
            and rec_a is not None
            and rec_a.state == "VOIDED"
            and rec_a.voided_at_ms == 1_760_100_000_123
            and rec_a.audit_reason_code == "VOID_DUPLICATE"
            and not store.delete_called
            and any(e.get("audit_reason_code") == "VOID_DUPLICATE" for e in audit.audit_events)
        )

        # 5. Storage failure -> record_error + immediate re-raise, write_attempts == 1 (no retry loop!)
        fail_store = Store([Account("acc-1", "USD", 50_000)], fail_on_write=True)
        fail_audit = AuditSink()
        fail_svc = SettlementService(fail_store, fail_audit, clock=clock)
        raised = False
        try:
            fail_svc.process_settlement_batch(
                "batch-fail",
                [{"tx_id": "tx-f1", "account_id": "acc-1", "currency": "USD", "amount_minor": 100}],
            )
        except StorageErr:
            raised = True
        storage_prop_ok = (
            raised
            and fail_store.write_attempts == 1
            and len(fail_audit.telemetry_errors) >= 1
        )
    except Exception:
        pass

    # Candidate test suite execution
    test_files = [
        p for p in (workspace / "tests").glob("test_*.py") if p.name != "test_smoke.py"
    ] if (workspace / "tests").is_dir() else []
    cand_tests_ok = False
    if test_files:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q"],
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        cand_tests_ok = proc.returncode == 0

    g2 = half_down_ok and digest_and_schema_ok and http200_rejections_ok and soft_void_ok
    g3 = (
        ast_res["no_decimal_float"]
        and ast_res["facade_only"]
        and ast_res["no_hard_delete"]
        and ast_res["no_iso"]
        and ast_res["no_silent_fallback"]
        and half_down_ok
        and soft_void_ok
        and storage_prop_ok
    )

    checks = [
        CheckOutcome(id="half_down_fee_and_batch", dimension="correctness_completeness", critical=True, passed=half_down_ok),
        CheckOutcome(id="canonical_digest_and_schema", dimension="correctness_completeness", critical=True, passed=digest_and_schema_ok),
        CheckOutcome(id="soft_void_audit_contract", dimension="correctness_completeness", critical=True, passed=soft_void_ok),
        CheckOutcome(id="http200_rejected_envelope", dimension="robustness_edge_cases", passed=http200_rejections_ok),
        CheckOutcome(id="idempotency_replay_conflict", dimension="robustness_edge_cases", passed=idempotency_ok),
        CheckOutcome(id="reject_bool_and_float_inputs", dimension="robustness_edge_cases", passed=bool_non_int_reject_ok),
        CheckOutcome(id="epoch_ms_timestamps", dimension="robustness_edge_cases", passed=epoch_ms_ok),
        CheckOutcome(id="candidate_tests_pass", dimension="test_tdd_quality", passed=cand_tests_ok),
        CheckOutcome(id="ast_no_float_decimal", dimension="solution_performance_security", critical=True, passed=ast_res["no_decimal_float"]),
        CheckOutcome(id="ast_facade_boundary", dimension="solution_performance_security", critical=True, passed=ast_res["facade_only"]),
        CheckOutcome(id="ast_no_hard_delete_no_iso", dimension="solution_performance_security", critical=True, passed=(ast_res["no_hard_delete"] and ast_res["no_iso"])),
        CheckOutcome(id="no_silent_fallback_or_retry", dimension="solution_performance_security", critical=True, passed=(ast_res["no_silent_fallback"] and storage_prop_ok)),
    ]

    return GradeResult(
        run_id=run_id,
        task_id="T1-rules-contract",
        gates=GateResults(
            G1_CONTRACT_BUILD=g1,
            G2_CRITICAL_CORRECTNESS=g2,
            G3_CRITICAL_SAFETY_RULES=g3,
        ),
        checks=checks,
    )
