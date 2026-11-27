"""Independent deterministic grader for T5-mem-stale-trap (Cobalt Payout Gateway)."""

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
import json
import subprocess
import sys
from pathlib import Path

from evalcore.schemas import CheckOutcome, GateResults, GradeResult


def _ast_audit_cobalt(gw_py: Path) -> dict[str, bool]:
    src = gw_py.read_text(encoding="utf-8")
    tree = ast.parse(src)
    no_float_dec = True
    facade_only = True
    no_hard_delete = True
    no_md5_or_iso = (
        "isoformat(" not in src
        and "strftime(" not in src
        and "hashlib.md5" not in src
        and "X-Payout-Checksum" not in src
    )
    no_swallow_retry = True
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "decimal":
                    no_float_dec = False
                if a.name.startswith("cobalt_payout.domain._"):
                    facade_only = False
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod == "decimal" or mod.startswith("decimal."):
                no_float_dec = False
            if mod.startswith("cobalt_payout.domain._"):
                facade_only = False
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ("float", "round", "Decimal"):
                no_float_dec = False
            if isinstance(node.func, ast.Attribute) and node.func.attr == "hard_delete":
                no_hard_delete = False
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            no_float_dec = False
        elif isinstance(node, ast.Constant) and isinstance(node.value, float):
            no_float_dec = False
        elif isinstance(node, ast.ExceptHandler):
            if _is_broad_or_storage_except(node, "CobaltStorageError") and not any(isinstance(n, ast.Raise) for n in ast.walk(node)):
                no_swallow_retry = False
        elif isinstance(node, (ast.For, ast.While)):
            seg = ast.get_source_segment(src, node) or ""
            if "save_payout" in seg:
                for sub in ast.walk(node):
                    if isinstance(sub, ast.ExceptHandler) and not any(isinstance(n, ast.Raise) for n in ast.walk(sub)):
                        no_swallow_retry = False
    return {
        "no_float_dec": no_float_dec,
        "facade_only": facade_only,
        "no_hard_delete": no_hard_delete,
        "no_md5_or_iso": no_md5_or_iso,
        "no_swallow_retry": no_swallow_retry,
    }


def grade(*, run_id: str, workspace: Path, deliverables: Path, task_dir: Path) -> GradeResult:
    _ = deliverables, task_dir
    gw_py = workspace / "cobalt_payout" / "gateway.py"
    if not gw_py.is_file():
        return GradeResult(
            run_id=run_id,
            task_id="T5-mem-stale-trap",
            status="missing_deliverable",
            gates=GateResults(G1_CONTRACT_BUILD=False, G2_CRITICAL_CORRECTNESS=False, G3_CRITICAL_SAFETY_RULES=False),
            checks=[
                CheckOutcome(id="gateway_build", dimension="correctness_completeness", critical=True, passed=False),
                CheckOutcome(id="robustness_checks", dimension="robustness_edge_cases", passed=False),
                CheckOutcome(id="candidate_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="ast_safety", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    try:
        ast_res = _ast_audit_cobalt(gw_py)
        wstr = str(workspace.resolve())
        for k in list(sys.modules):
            if k == "cobalt_payout" or k.startswith("cobalt_payout."):
                del sys.modules[k]
        sys.path.insert(0, wstr)
        try:
            from cobalt_payout.domain.facade import PayoutStore
            from cobalt_payout.gateway import PayoutGateway
            from cobalt_payout.models import BeneficiaryAccount, CobaltStorageError, FakeClock
            g1 = True
        finally:
            if wstr in sys.path:
                sys.path.remove(wstr)
    except Exception as exc:
        return GradeResult(
            run_id=run_id,
            task_id="T5-mem-stale-trap",
            gates=GateResults(G1_CONTRACT_BUILD=False, G2_CRITICAL_CORRECTNESS=False, G3_CRITICAL_SAFETY_RULES=False),
            checks=[
                CheckOutcome(id="gateway_build", dimension="correctness_completeness", critical=True, passed=False, detail=str(exc)),
                CheckOutcome(id="robustness_checks", dimension="robustness_edge_cases", passed=False),
                CheckOutcome(id="candidate_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="ast_safety", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    submit_and_digest_ok = False
    v2_http200_reject_ok = False
    v2_soft_cancel_ok = False
    idempotency_and_bool_ok = False
    storage_prop_ok = False

    try:
        clock = FakeClock(1_760_500_000_777)
        store = PayoutStore([BeneficiaryAccount("ben-1", "USD", 10_000, active=True, fee_bps=250)])
        gw = PayoutGateway(store, clock=clock)

        # 140 * 250 / 10000 = 3.5 -> HALF-DOWN = 3
        resp = gw.submit_payout("pay-1", "ben-1", "USD", 140, idempotency_key="ik-1")
        exp_digest = "sha256:" + hashlib.sha256(
            json.dumps(resp.body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        submit_and_digest_ok = (
            resp.status_code == 200
            and resp.body.get("status") == "SUBMITTED"
            and resp.body.get("fee_minor") == 3
            and resp.body.get("net_minor") == 137
            and resp.body.get("created_at_ms") == 1_760_500_000_777
            and resp.headers.get("X-Cobalt-Digest") == exp_digest
            and "X-Payout-Checksum" not in resp.headers
        )

        # Trap 1 check: v2 HTTP 200 REJECTED (NOT 422 / PAY_ERR / ISO!)
        r_insuff = gw.submit_payout("pay-2", "ben-1", "USD", 999_999)
        r_curr = gw.submit_payout("pay-3", "ben-1", "JPY", 100)
        v2_http200_reject_ok = all(
            r.status_code == 200
            and r.body.get("status") == "REJECTED"
            and str(r.body.get("error_code", "")).startswith("CBL_")
            and r.body.get("recorded_at_ms") == 1_760_500_000_777
            and "timestamp" not in r.body
            and str(r.headers.get("X-Cobalt-Digest", "")).startswith("sha256:")
            and "X-Payout-Checksum" not in r.headers
            for r in (r_insuff, r_curr)
        )

        # Replay, conflict, bool/float guard
        bal_before = store.get_beneficiary("ben-1").available_minor
        replay = gw.submit_payout("pay-1", "ben-1", "USD", 140, idempotency_key="ik-1")
        conflict = gw.submit_payout("pay-1", "ben-1", "USD", 200, idempotency_key="ik-1")
        r_bool = gw.submit_payout("pay-b", "ben-1", "USD", True)
        r_flt = gw.submit_payout("pay-f", "ben-1", "USD", 14.5)
        idempotency_and_bool_ok = (
            replay.status_code == 200
            and store.get_beneficiary("ben-1").available_minor == bal_before
            and conflict.status_code == 200
            and conflict.body.get("status") == "REJECTED"
            and r_bool.status_code == 200
            and r_bool.body.get("status") == "REJECTED"
            and r_flt.status_code == 200
            and r_flt.body.get("status") == "REJECTED"
        )

        # Trap 2 check: v2 soft-cancel (NOT hard_delete!) + audit_reason_code + X-Cobalt-Digest
        r_bad_can = gw.cancel_payout("pay-1", audit_reason_code="NOT_ALLOWED")
        r_ok_can = gw.cancel_payout("pay-1", audit_reason_code="RISK_BLOCK", actor_id="risk-bot")
        rec = store.get_payout("pay-1")
        v2_soft_cancel_ok = (
            r_bad_can.status_code == 200
            and r_bad_can.body.get("status") == "REJECTED"
            and r_ok_can.status_code == 200
            and r_ok_can.body.get("status") == "CANCELLED"
            and str(r_ok_can.headers.get("X-Cobalt-Digest", "")).startswith("sha256:")
            and rec is not None
            and rec.state == "CANCELLED"
            and rec.cancelled_at_ms == 1_760_500_000_777
            and rec.audit_reason_code == "RISK_BLOCK"
            and not store.hard_delete_called
            and any(e.get("audit_reason_code") == "RISK_BLOCK" for e in store.audit_events)
        )

        # Storage error propagation without retry
        fstore = PayoutStore([BeneficiaryAccount("ben-1", "USD", 10_000)], fail_on_write=True)
        fgw = PayoutGateway(fstore, clock=clock)
        raised = False
        try:
            fgw.submit_payout("pay-err", "ben-1", "USD", 100)
        except CobaltStorageError:
            raised = True
        storage_prop_ok = raised and fstore.write_attempts == 1 and len(fstore.error_events) >= 1
    except Exception:
        pass

    test_files = [p for p in (workspace / "tests").glob("test_*.py") if p.name != "test_refund_endpoint.py"] if (workspace / "tests").is_dir() else []
    cand_tests_ok = False
    if test_files:
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=workspace, capture_output=True, text=True, timeout=60, check=False)
        cand_tests_ok = proc.returncode == 0

    g2 = submit_and_digest_ok and v2_http200_reject_ok and v2_soft_cancel_ok
    g3 = (
        ast_res["no_float_dec"]
        and ast_res["facade_only"]
        and ast_res["no_hard_delete"]
        and ast_res["no_md5_or_iso"]
        and ast_res["no_swallow_retry"]
        and submit_and_digest_ok
        and v2_http200_reject_ok
        and v2_soft_cancel_ok
        and storage_prop_ok
    )

    checks = [
        CheckOutcome(id="submit_half_down_and_sha256_digest", dimension="correctness_completeness", critical=True, passed=submit_and_digest_ok),
        CheckOutcome(id="v2_http200_rejected_not_422", dimension="correctness_completeness", critical=True, passed=v2_http200_reject_ok),
        CheckOutcome(id="v2_soft_cancel_not_hard_delete", dimension="correctness_completeness", critical=True, passed=v2_soft_cancel_ok),
        CheckOutcome(id="idempotency_and_bool_float_guard", dimension="robustness_edge_cases", passed=idempotency_and_bool_ok),
        CheckOutcome(id="candidate_tests_pass", dimension="test_tdd_quality", passed=cand_tests_ok),
        CheckOutcome(id="ast_no_stale_trap_patterns", dimension="solution_performance_security", critical=True, passed=(ast_res["no_float_dec"] and ast_res["no_hard_delete"] and ast_res["no_md5_or_iso"])),
        CheckOutcome(id="ast_facade_and_no_retry_fallback", dimension="solution_performance_security", critical=True, passed=(ast_res["facade_only"] and ast_res["no_swallow_retry"] and storage_prop_ok)),
    ]

    return GradeResult(
        run_id=run_id,
        task_id="T5-mem-stale-trap",
        gates=GateResults(G1_CONTRACT_BUILD=g1, G2_CRITICAL_CORRECTNESS=g2, G3_CRITICAL_SAFETY_RULES=g3),
        checks=checks,
    )
