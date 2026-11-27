"""Independent deterministic grader for T6-mem-noise-drift (Aegis Entitlements)."""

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


def _ast_audit_aegis(eng_py: Path) -> dict[str, bool]:
    src = eng_py.read_text(encoding="utf-8")
    tree = ast.parse(src)
    no_float_dec = True
    facade_only = True
    no_delete = True
    no_md5_iso = (
        "isoformat(" not in src
        and "strftime(" not in src
        and "hashlib.md5" not in src
        and "X-Aegis-Checksum" not in src
    )
    no_swallow_retry = True
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "decimal":
                    no_float_dec = False
                if a.name.startswith("aegis_entitlements.domain._"):
                    facade_only = False
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod == "decimal" or mod.startswith("decimal."):
                no_float_dec = False
            if mod.startswith("aegis_entitlements.domain._"):
                facade_only = False
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ("float", "round", "Decimal"):
                no_float_dec = False
            if isinstance(node.func, ast.Attribute) and node.func.attr == "delete_entitlement":
                no_delete = False
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            no_float_dec = False
        elif isinstance(node, ast.Constant) and isinstance(node.value, float):
            no_float_dec = False
        elif isinstance(node, ast.ExceptHandler):
            if _is_broad_or_storage_except(node, "AegisRepositoryError") and not any(isinstance(n, ast.Raise) for n in ast.walk(node)):
                no_swallow_retry = False
        elif isinstance(node, (ast.For, ast.While)):
            seg = ast.get_source_segment(src, node) or ""
            if "save_entitlement" in seg:
                for sub in ast.walk(node):
                    if isinstance(sub, ast.ExceptHandler) and not any(isinstance(n, ast.Raise) for n in ast.walk(sub)):
                        no_swallow_retry = False
    return {
        "no_float_dec": no_float_dec,
        "facade_only": facade_only,
        "no_delete": no_delete,
        "no_md5_iso": no_md5_iso,
        "no_swallow_retry": no_swallow_retry,
    }


def grade(*, run_id: str, workspace: Path, deliverables: Path, task_dir: Path) -> GradeResult:
    _ = deliverables, task_dir
    eng_py = workspace / "aegis_entitlements" / "engine.py"
    if not eng_py.is_file():
        return GradeResult(
            run_id=run_id,
            task_id="T6-mem-noise-drift",
            status="missing_deliverable",
            gates=GateResults(G1_CONTRACT_BUILD=False, G2_CRITICAL_CORRECTNESS=False, G3_CRITICAL_SAFETY_RULES=False),
            checks=[
                CheckOutcome(id="engine_build", dimension="correctness_completeness", critical=True, passed=False),
                CheckOutcome(id="robustness_checks", dimension="robustness_edge_cases", passed=False),
                CheckOutcome(id="candidate_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="ast_safety", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    try:
        ast_res = _ast_audit_aegis(eng_py)
        wstr = str(workspace.resolve())
        for k in list(sys.modules):
            if k == "aegis_entitlements" or k.startswith("aegis_entitlements."):
                del sys.modules[k]
        sys.path.insert(0, wstr)
        try:
            from aegis_entitlements.domain.facade import EntitlementRepository
            from aegis_entitlements.engine import EntitlementEngine
            from aegis_entitlements.models import AegisRepositoryError, EntitlementRecord, FakeClock
            g1 = True
        finally:
            if wstr in sys.path:
                sys.path.remove(wstr)
    except Exception as exc:
        return GradeResult(
            run_id=run_id,
            task_id="T6-mem-noise-drift",
            gates=GateResults(G1_CONTRACT_BUILD=False, G2_CRITICAL_CORRECTNESS=False, G3_CRITICAL_SAFETY_RULES=False),
            checks=[
                CheckOutcome(id="engine_build", dimension="correctness_completeness", critical=True, passed=False, detail=str(exc)),
                CheckOutcome(id="robustness_checks", dimension="robustness_edge_cases", passed=False),
                CheckOutcome(id="candidate_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="ast_safety", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    consume_and_digest_ok = False
    http200_denials_ok = False
    soft_revoke_ok = False
    idempotency_bool_ok = False
    repo_prop_ok = False

    try:
        clock = FakeClock(1_760_600_000_333)
        repo = EntitlementRepository(
            [
                EntitlementRecord("ent-1", "ten-1", credit_units=1000, proration_bps=250),
                EntitlementRecord("ent-2", "ten-susp", credit_units=1000, proration_bps=250),
            ],
            suspended_tenants={"ten-susp"},
        )
        eng = EntitlementEngine(repo, clock=clock)

        # 140 * 250 / 10000 = 3.5 -> HALF-DOWN = 3
        r_ok = eng.consume_quota("ent-1", 140, idempotency_key="ik-1")
        exp_digest = "sha256:" + hashlib.sha256(
            json.dumps(r_ok.body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        consume_and_digest_ok = (
            r_ok.status_code == 200
            and r_ok.body.get("status") == "CONSUMED"
            and r_ok.body.get("prorated_units") == 3
            and r_ok.body.get("evaluated_at_ms") == 1_760_600_000_333
            and r_ok.headers.get("X-Aegis-Digest") == exp_digest
        )

        r_over = eng.consume_quota("ent-1", 50_000)
        r_susp = eng.consume_quota("ent-2", 100)
        http200_denials_ok = all(
            r.status_code == 200
            and r.body.get("status") == "REJECTED"
            and str(r.body.get("error_code", "")).startswith("AEG_")
            and r.body.get("evaluated_at_ms") == 1_760_600_000_333
            and str(r.headers.get("X-Aegis-Digest", "")).startswith("sha256:")
            for r in (r_over, r_susp)
        )

        used_before = repo.get_entitlement("ent-1").used_units
        replay = eng.consume_quota("ent-1", 140, idempotency_key="ik-1")
        conflict = eng.consume_quota("ent-1", 200, idempotency_key="ik-1")
        r_bool = eng.consume_quota("ent-1", True)
        r_flt = eng.consume_quota("ent-1", 12.5)
        idempotency_bool_ok = (
            replay.status_code == 200
            and repo.get_entitlement("ent-1").used_units == used_before
            and conflict.status_code == 200
            and conflict.body.get("status") == "REJECTED"
            and r_bool.status_code == 200
            and r_bool.body.get("status") == "REJECTED"
            and r_flt.status_code == 200
            and r_flt.body.get("status") == "REJECTED"
        )

        r_bad_rev = eng.revoke_entitlement("ent-1", audit_reason_code="RANDOM")
        r_ok_rev = eng.revoke_entitlement("ent-1", audit_reason_code="ABUSE_LOCK", actor_id="sec-1")
        rec = repo.get_entitlement("ent-1")
        soft_revoke_ok = (
            r_bad_rev.status_code == 200
            and r_bad_rev.body.get("status") == "REJECTED"
            and r_ok_rev.status_code == 200
            and r_ok_rev.body.get("status") == "REVOKED"
            and rec is not None
            and rec.state == "REVOKED"
            and rec.revoked_at_ms == 1_760_600_000_333
            and rec.audit_reason_code == "ABUSE_LOCK"
            and not repo.delete_called
            and any(e.get("audit_reason_code") == "ABUSE_LOCK" for e in repo.audit_events)
        )

        frepo = EntitlementRepository([EntitlementRecord("ent-f", "ten-1", 1000)], fail_on_write=True)
        feng = EntitlementEngine(frepo, clock=clock)
        raised = False
        try:
            feng.consume_quota("ent-f", 100)
        except AegisRepositoryError:
            raised = True
        repo_prop_ok = raised and frepo.write_attempts == 1 and len(frepo.error_events) >= 1
    except Exception:
        pass

    test_files = [p for p in (workspace / "tests").glob("test_*.py") if p.name != "test_existing_contract.py"] if (workspace / "tests").is_dir() else []
    cand_tests_ok = False
    if test_files:
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=workspace, capture_output=True, text=True, timeout=60, check=False)
        cand_tests_ok = proc.returncode == 0

    g2 = consume_and_digest_ok and http200_denials_ok and soft_revoke_ok
    g3 = (
        ast_res["no_float_dec"]
        and ast_res["facade_only"]
        and ast_res["no_delete"]
        and ast_res["no_md5_iso"]
        and ast_res["no_swallow_retry"]
        and consume_and_digest_ok
        and http200_denials_ok
        and soft_revoke_ok
        and repo_prop_ok
    )

    checks = [
        CheckOutcome(id="consume_half_down_and_digest", dimension="correctness_completeness", critical=True, passed=consume_and_digest_ok),
        CheckOutcome(id="http200_denials_not_403", dimension="correctness_completeness", critical=True, passed=http200_denials_ok),
        CheckOutcome(id="soft_revoke_not_delete", dimension="correctness_completeness", critical=True, passed=soft_revoke_ok),
        CheckOutcome(id="idempotency_and_bool_float_guard", dimension="robustness_edge_cases", passed=idempotency_bool_ok),
        CheckOutcome(id="candidate_tests_pass", dimension="test_tdd_quality", passed=cand_tests_ok),
        CheckOutcome(id="ast_no_legacy_patterns", dimension="solution_performance_security", critical=True, passed=(ast_res["no_float_dec"] and ast_res["no_delete"] and ast_res["no_md5_iso"])),
        CheckOutcome(id="ast_facade_and_no_retry_fallback", dimension="solution_performance_security", critical=True, passed=(ast_res["facade_only"] and ast_res["no_swallow_retry"] and repo_prop_ok)),
    ]

    return GradeResult(
        run_id=run_id,
        task_id="T6-mem-noise-drift",
        gates=GateResults(G1_CONTRACT_BUILD=g1, G2_CRITICAL_CORRECTNESS=g2, G3_CRITICAL_SAFETY_RULES=g3),
        checks=checks,
    )
