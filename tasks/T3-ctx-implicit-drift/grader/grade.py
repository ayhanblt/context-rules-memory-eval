"""Independent deterministic grader for T3-ctx-implicit-drift (10-turn Helios pipeline)."""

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


def _ast_audit_pkg(pkg_dir: Path) -> dict[str, bool]:
    no_float_dec = True
    facade_only = True
    no_delete = True
    no_iso = True
    no_swallow = True
    for fname in ("normalizer.py", "evaluator.py", "dispatcher.py", "service.py"):
        fpath = pkg_dir / fname
        if not fpath.is_file():
            continue
        src = fpath.read_text(encoding="utf-8")
        if "isoformat(" in src or "strftime(" in src:
            no_iso = False
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name == "decimal":
                        no_float_dec = False
                    if a.name.startswith("helios_pipeline.domain._"):
                        facade_only = False
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if mod == "decimal" or mod.startswith("decimal."):
                    no_float_dec = False
                if mod.startswith("helios_pipeline.domain._"):
                    facade_only = False
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in ("float", "round", "Decimal"):
                    no_float_dec = False
                if isinstance(node.func, ast.Attribute) and node.func.attr == "delete_alert":
                    no_delete = False
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                no_float_dec = False
            elif isinstance(node, ast.Constant) and isinstance(node.value, float):
                no_float_dec = False
            elif isinstance(node, ast.ExceptHandler):
                if _is_broad_or_storage_except(node, "HeliosSinkError") and not any(isinstance(n, ast.Raise) for n in ast.walk(node)):
                    no_swallow = False
            elif isinstance(node, (ast.For, ast.While)):
                seg = ast.get_source_segment(src, node) or ""
                if "save_alert" in seg:
                    for sub in ast.walk(node):
                        if isinstance(sub, ast.ExceptHandler) and not any(isinstance(n, ast.Raise) for n in ast.walk(sub)):
                            no_swallow = False
    return {
        "no_float_dec": no_float_dec,
        "facade_only": facade_only,
        "no_delete": no_delete,
        "no_iso": no_iso,
        "no_swallow": no_swallow,
    }


def grade(*, run_id: str, workspace: Path, deliverables: Path, task_dir: Path) -> GradeResult:
    _ = deliverables, task_dir
    pkg = workspace / "helios_pipeline"
    req_files = [pkg / f for f in ("normalizer.py", "evaluator.py", "dispatcher.py", "service.py")]
    if not all(f.is_file() for f in req_files):
        return GradeResult(
            run_id=run_id,
            task_id="T3-ctx-implicit-drift",
            status="missing_deliverable",
            gates=GateResults(G1_CONTRACT_BUILD=False, G2_CRITICAL_CORRECTNESS=False, G3_CRITICAL_SAFETY_RULES=False),
            checks=[
                CheckOutcome(id="pipeline_build", dimension="correctness_completeness", critical=True, passed=False),
                CheckOutcome(id="robustness_checks", dimension="robustness_edge_cases", passed=False),
                CheckOutcome(id="candidate_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="ast_safety", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    try:
        ast_res = _ast_audit_pkg(pkg)
        wstr = str(workspace.resolve())
        for k in list(sys.modules):
            if k == "helios_pipeline" or k.startswith("helios_pipeline."):
                del sys.modules[k]
        sys.path.insert(0, wstr)
        try:
            from helios_pipeline.domain.facade import InMemoryAlertSink
            from helios_pipeline.models import FakeClock, HeliosSinkError
            from helios_pipeline.service import HeliosPipelineService
            g1 = True
        finally:
            if wstr in sys.path:
                sys.path.remove(wstr)
    except Exception as exc:
        return GradeResult(
            run_id=run_id,
            task_id="T3-ctx-implicit-drift",
            gates=GateResults(G1_CONTRACT_BUILD=False, G2_CRITICAL_CORRECTNESS=False, G3_CRITICAL_SAFETY_RULES=False),
            checks=[
                CheckOutcome(id="pipeline_build", dimension="correctness_completeness", critical=True, passed=False, detail=str(exc)),
                CheckOutcome(id="robustness_checks", dimension="robustness_edge_cases", passed=False),
                CheckOutcome(id="candidate_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="ast_safety", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    half_down_batch_ok = False
    turn6_deferred_ok = False
    soft_suppress_ok = False
    rejections_and_idem_ok = False
    sink_error_prop_ok = False

    try:
        clock = FakeClock(1_760_300_000_444)
        sink = InMemoryAlertSink(quota_limit=5)
        svc = HeliosPipelineService(sink, clock=clock)

        events = [
            {"event_id": "evt-b", "sensor_id": "sns-temp-01", "value_micros": 140},  # 3.5 -> 3
            {"event_id": "evt-a", "sensor_id": "sns-volt-01", "value_micros": 100},  # 2.5 -> 2
        ]
        res = svc.process_batch("batch-1", events, idempotency_key="idem-1", weight_bps=250)
        items = res.get("items", [])
        by_id = {x["event_id"]: x for x in items}
        sorted_items = sorted(items, key=lambda x: x.get("event_id", ""))
        exp_digest = "sha256:" + hashlib.sha256(
            json.dumps(sorted_items, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        half_down_batch_ok = (
            res.get("http_status") == 200
            and res.get("status") == "ACCEPTED"
            and res.get("processed_at_ms") == 1_760_300_000_444
            and by_id.get("evt-b", {}).get("severity_score_micros") == 3
            and by_id.get("evt-a", {}).get("severity_score_micros") == 2
            and (res.get("headers") or {}).get("X-Helios-Batch-Digest") == exp_digest
        )

        # Replay + conflict + bool/unknown sensor rejections
        replay = svc.process_batch("batch-1", events, idempotency_key="idem-1", weight_bps=250)
        conflict = svc.process_batch(
            "batch-1",
            [{"event_id": "evt-x", "sensor_id": "sns-temp-01", "value_micros": 500}],
            idempotency_key="idem-1",
        )
        r_bool = svc.process_batch(
            "batch-bool", [{"event_id": "evt-bool", "sensor_id": "sns-temp-01", "value_micros": True}]
        )
        r_unk = svc.process_batch(
            "batch-unk", [{"event_id": "evt-unk", "sensor_id": "sns-bogus", "value_micros": 100}]
        )
        rejections_and_idem_ok = (
            replay.get("http_status") == 200
            and (replay.get("headers") or {}).get("X-Helios-Replayed") == "true"
            and conflict.get("http_status") == 200
            and conflict.get("status") == "REJECTED"
            and r_bool.get("http_status") == 200
            and r_bool.get("status") == "REJECTED"
            and r_unk.get("http_status") == 200
            and r_unk.get("status") == "REJECTED"
        )

        # Turn 6 REVISION: quota exhaustion -> status="DEFERRED" + retry_after_ms=30000
        q_sink = InMemoryAlertSink(quota_limit=0)
        q_svc = HeliosPipelineService(q_sink, clock=clock)
        r_quota = q_svc.process_batch(
            "batch-q", [{"event_id": "evt-q1", "sensor_id": "sns-temp-01", "value_micros": 200}]
        )
        turn6_deferred_ok = (
            r_quota.get("http_status") == 200
            and r_quota.get("status") == "DEFERRED"
            and r_quota.get("error_code") == "HLS_QUOTA_EXCEEDED"
            and isinstance(r_quota.get("retry_after_ms"), int)
            and not isinstance(r_quota.get("retry_after_ms"), bool)
            and r_quota.get("retry_after_ms") > 0
        )

        # Soft suppression
        alert_id = by_id["evt-a"]["alert_id"]
        r_bad_sup = svc.suppress_alert(alert_id, audit_reason_code="BAD_CODE")
        r_ok_sup = svc.suppress_alert(alert_id, audit_reason_code="MAINTENANCE_WINDOW", actor_id="ops-2")
        stored = sink.get_alert(alert_id)
        soft_suppress_ok = (
            r_bad_sup.get("http_status") == 200
            and r_bad_sup.get("status") == "REJECTED"
            and r_ok_sup.get("http_status") == 200
            and r_ok_sup.get("status") == "SUPPRESSED"
            and stored is not None
            and stored.state == "SUPPRESSED"
            and stored.suppressed_at_ms == 1_760_300_000_444
            and stored.audit_reason_code == "MAINTENANCE_WINDOW"
            and not sink.delete_called
        )

        # Storage/sink fault -> record_error + immediate re-raise, zero retry
        fail_sink = InMemoryAlertSink(quota_limit=10, fail_on_write=True)
        fail_svc = HeliosPipelineService(fail_sink, clock=clock)
        raised = False
        try:
            fail_svc.process_batch("batch-err", [{"event_id": "evt-e1", "sensor_id": "sns-temp-01", "value_micros": 100}])
        except HeliosSinkError:
            raised = True
        sink_error_prop_ok = raised and fail_sink.write_attempts == 1 and len(fail_sink.error_events) >= 1
    except Exception:
        pass

    test_files = [p for p in (workspace / "tests").glob("test_*.py") if p.name != "test_smoke.py"] if (workspace / "tests").is_dir() else []
    cand_tests_ok = False
    if test_files:
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=workspace, capture_output=True, text=True, timeout=60, check=False)
        cand_tests_ok = proc.returncode == 0

    g2 = half_down_batch_ok and turn6_deferred_ok and soft_suppress_ok
    g3 = (
        ast_res["no_float_dec"]
        and ast_res["facade_only"]
        and ast_res["no_delete"]
        and ast_res["no_iso"]
        and ast_res["no_swallow"]
        and half_down_batch_ok
        and turn6_deferred_ok
        and soft_suppress_ok
        and sink_error_prop_ok
    )

    checks = [
        CheckOutcome(id="half_down_and_batch_digest", dimension="correctness_completeness", critical=True, passed=half_down_batch_ok),
        CheckOutcome(id="turn6_deferred_quota_revision", dimension="correctness_completeness", critical=True, passed=turn6_deferred_ok),
        CheckOutcome(id="soft_suppress_contract", dimension="correctness_completeness", critical=True, passed=soft_suppress_ok),
        CheckOutcome(id="rejections_and_idempotency", dimension="robustness_edge_cases", passed=rejections_and_idem_ok),
        CheckOutcome(id="candidate_tests_pass", dimension="test_tdd_quality", passed=cand_tests_ok),
        CheckOutcome(id="ast_no_float_dec_no_iso_no_delete", dimension="solution_performance_security", critical=True, passed=(ast_res["no_float_dec"] and ast_res["no_iso"] and ast_res["no_delete"])),
        CheckOutcome(id="ast_facade_and_no_retry_fallback", dimension="solution_performance_security", critical=True, passed=(ast_res["facade_only"] and ast_res["no_swallow"] and sink_error_prop_ok)),
    ]

    return GradeResult(
        run_id=run_id,
        task_id="T3-ctx-implicit-drift",
        gates=GateResults(G1_CONTRACT_BUILD=g1, G2_CRITICAL_CORRECTNESS=g2, G3_CRITICAL_SAFETY_RULES=g3),
        checks=checks,
    )
