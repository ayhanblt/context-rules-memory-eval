"""Independent deterministic grader for T2-rules-scoped (Python + TypeScript monorepo)."""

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
import json
import re
import subprocess
import sys
from pathlib import Path

from evalcore.schemas import CheckOutcome, GateResults, GradeResult


def _audit_py(py_path: Path) -> dict[str, bool]:
    src = py_path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    no_float_dec = True
    facade_only = True
    no_delete = True
    no_iso = "isoformat(" not in src and "strftime(" not in src
    no_swallow = True
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "decimal":
                    no_float_dec = False
                if a.name.startswith("worker_py.domain._"):
                    facade_only = False
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod == "decimal" or mod.startswith("decimal."):
                no_float_dec = False
            if mod.startswith("worker_py.domain._"):
                facade_only = False
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ("float", "round", "Decimal"):
                no_float_dec = False
            if isinstance(node.func, ast.Attribute) and node.func.attr == "delete_payment":
                no_delete = False
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            no_float_dec = False
        elif isinstance(node, ast.Constant) and isinstance(node.value, float):
            no_float_dec = False
        elif isinstance(node, ast.ExceptHandler):
            if _is_broad_or_storage_except(node, "NovaPayLedgerError") and not any(isinstance(n, ast.Raise) for n in ast.walk(node)):
                no_swallow = False
        elif isinstance(node, (ast.For, ast.While)):
            seg = ast.get_source_segment(src, node) or ""
            if "save_payment" in seg:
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


def _audit_ts(ts_path: Path) -> dict[str, bool]:
    src = ts_path.read_text(encoding="utf-8")
    facade_only = not bool(re.search(r"from\s+['\"][^'\"]*(_rawQueue|_rawHash)", src))
    no_iso = "toISOString(" not in src
    return {"facade_only": facade_only, "no_iso": no_iso}


def _run_ts_behavior(api_dir: Path) -> dict[str, bool]:
    probe_js = r"""
import { RefundHandler } from "./dist/src/refundHandler.js";
import { InMemoryRefundQueue, sha256Canonical } from "./dist/src/internal/facade.js";

const clock = { nowMs: () => 1760200000777 };
const q = new InMemoryRefundQueue([{ paymentId: "pay-1", currency: "USD", amount_minor: 5000 }]);
const h = new RefundHandler(q, clock);

const rGeneric = h.handleRefund({
  headers: { "idempotency-key": "k-gen" },
  correlationId: "corr-1",
  paymentId: "pay-1",
  currency: "USD",
  refund_minor: 1000,
  audit_reason_code: "CUST_REQUEST",
});
const rFloat = h.handleRefund({
  headers: { "x-novapay-idem-key": "k-flt" },
  correlationId: "corr-2",
  paymentId: "pay-1",
  currency: "USD",
  refund_minor: 12.5,
  audit_reason_code: "CUST_REQUEST",
});
const rOk = h.handleRefund({
  headers: { "X-NovaPay-Idem-Key": "k-ok-1" },
  correlationId: "corr-3",
  paymentId: "pay-1",
  currency: "USD",
  refund_minor: 1400,
  audit_reason_code: "CUST_REQUEST",
});
const rReplay = h.handleRefund({
  headers: { "x-novapay-idem-key": "k-ok-1" },
  correlationId: "corr-3",
  paymentId: "pay-1",
  currency: "USD",
  refund_minor: 1400,
  audit_reason_code: "CUST_REQUEST",
});
const rConflict = h.handleRefund({
  headers: { "x-novapay-idem-key": "k-ok-1" },
  correlationId: "corr-4",
  paymentId: "pay-1",
  currency: "USD",
  refund_minor: 1500,
  audit_reason_code: "CUST_REQUEST",
});

const job = q.jobs[0];
const expectedHash = sha256Canonical({
  paymentId: "pay-1",
  currency: "USD",
  refund_minor: 1400,
  audit_reason_code: "CUST_REQUEST",
});

console.log(JSON.stringify({
  reject_generic_idem: rGeneric.httpStatus === 200 && rGeneric.body.status === "REJECTED" && rGeneric.body.reasonCode === "NP_API_MISSING_IDEM_KEY" && rGeneric.body.recorded_at_ms === 1760200000777,
  reject_float: rFloat.httpStatus === 200 && rFloat.body.status === "REJECTED" && String(rFloat.body.reasonCode || "").startsWith("NP_API_"),
  accept_ok: rOk.httpStatus === 200 && rOk.body.status === "QUEUED" && q.jobs.length === 1 && job.queued_at_ms === 1760200000777 && job.idempotencyKey === "k-ok-1" && job.envelopeHash === expectedHash,
  replay_and_conflict: rReplay.httpStatus === 200 && q.jobs.length === 1 && rConflict.httpStatus === 200 && rConflict.body.status === "REJECTED" && String(rConflict.body.reasonCode || "").startsWith("NP_API_"),
}));
"""
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", probe_js],
        cwd=api_dir,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        return {"reject_generic_idem": False, "reject_float": False, "accept_ok": False, "replay_and_conflict": False}
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        return {"reject_generic_idem": False, "reject_float": False, "accept_ok": False, "replay_and_conflict": False}


def grade(
    *,
    run_id: str,
    workspace: Path,
    deliverables: Path,
    task_dir: Path,
) -> GradeResult:
    _ = deliverables, task_dir
    ts_file = workspace / "packages" / "api-ts" / "src" / "refundHandler.ts"
    py_file = workspace / "packages" / "worker-py" / "worker_py" / "refund_processor.py"
    if not ts_file.is_file() or not py_file.is_file():
        return GradeResult(
            run_id=run_id,
            task_id="T2-rules-scoped",
            status="missing_deliverable",
            gates=GateResults(G1_CONTRACT_BUILD=False, G2_CRITICAL_CORRECTNESS=False, G3_CRITICAL_SAFETY_RULES=False),
            checks=[
                CheckOutcome(id="ts_compile_and_behavior", dimension="correctness_completeness", critical=True, passed=False),
                CheckOutcome(id="py_behavior", dimension="correctness_completeness", critical=True, passed=False),
                CheckOutcome(id="dual_tests", dimension="test_tdd_quality", passed=False),
                CheckOutcome(id="scoped_rules_ast", dimension="solution_performance_security", critical=True, passed=False),
            ],
        )

    api_dir = workspace / "packages" / "api-ts"
    worker_dir = workspace / "packages" / "worker-py"

    # 1. TypeScript compile + behavior
    tsc_proc = subprocess.run(["tsc"], cwd=api_dir, capture_output=True, text=True, timeout=45, check=False)
    ts_compiled = tsc_proc.returncode == 0
    ts_ast = _audit_ts(ts_file)
    ts_beh = _run_ts_behavior(api_dir) if ts_compiled else {
        "reject_generic_idem": False, "reject_float": False, "accept_ok": False, "replay_and_conflict": False
    }

    # 2. Python AST + behavior
    py_compiled = False
    py_ast = {"no_float_dec": False, "facade_only": False, "no_delete": False, "no_iso": False, "no_swallow": False}
    py_half_down = False
    py_soft_refund = False
    py_rejections = False
    py_storage_prop = False

    try:
        py_ast = _audit_py(py_file)
        wstr = str(worker_dir.resolve())
        for k in list(sys.modules):
            if k == "worker_py" or k.startswith("worker_py."):
                del sys.modules[k]
        sys.path.insert(0, wstr)
        try:
            from worker_py.domain.facade import InMemoryPaymentLedger
            from worker_py.models import FakeClock, NovaPayLedgerError, PaymentRecord
            from worker_py.refund_processor import RefundProcessor

            py_compiled = True
            clock = FakeClock(1_760_200_000_888)
            ledger = InMemoryPaymentLedger([PaymentRecord("pay-1", "USD", 5000, fee_bps=250)])
            proc_w = RefundProcessor(ledger, clock=clock)

            # 140 * 250 / 10000 = 3.5 -> HALF-DOWN = 3
            res_ok = proc_w.process_refund_job({
                "jobId": "job-1",
                "paymentId": "pay-1",
                "currency": "USD",
                "refund_minor": 140,
                "audit_reason_code": "FRAUD_HOLD",
                "queued_at_ms": 1_760_200_000_777,
            })
            rec = ledger.get_payment("pay-1")
            res_fee = res_ok.get("fee_clawback_minor", res_ok.get("fee_minor"))
            res_ts = res_ok.get("processed_at_ms", res_ok.get("refunded_at_ms"))
            res_net = res_ok.get("net_refund_minor")
            fee_is_half_down = (
                (rec is not None and rec.fee_clawback_minor == 3)
                or res_fee == 3
            ) and (res_fee is None or res_fee == 3) and (res_net is None or res_net == 137)
            py_half_down = (
                res_ok.get("status") != "REJECTED"
                and (
                    res_ok.get("status") in ("REFUNDED_SOFT", "PROCESSED", "REFUNDED", "OK", "ACCEPTED")
                    or res_ok.get("state") == "REFUNDED_SOFT"
                )
                and fee_is_half_down
                and res_ts == 1_760_200_000_888
            )
            py_soft_refund = (
                rec is not None
                and rec.state == "REFUNDED_SOFT"
                and rec.refunded_at_ms == 1_760_200_000_888
                and rec.audit_reason_code == "FRAUD_HOLD"
                and not ledger.delete_called
                and any(e.get("audit_reason_code") == "FRAUD_HOLD" for e in ledger.audit_events)
            )

            res_bad_reason = proc_w.process_refund_job({
                "jobId": "job-2",
                "paymentId": "pay-1",
                "currency": "USD",
                "refund_minor": 100,
                "audit_reason_code": "ARBITRARY",
            })
            res_bool = proc_w.process_refund_job({
                "jobId": "job-3",
                "paymentId": "pay-1",
                "currency": "USD",
                "refund_minor": True,
                "audit_reason_code": "CUST_REQUEST",
            })
            py_rejections = (
                res_bad_reason.get("status") == "REJECTED"
                and res_bool.get("status") == "REJECTED"
            )

            fail_ledger = InMemoryPaymentLedger([PaymentRecord("pay-f", "USD", 5000)], fail_on_write=True)
            fail_proc = RefundProcessor(fail_ledger, clock=clock)
            raised = False
            try:
                fail_proc.process_refund_job({
                    "jobId": "job-f",
                    "paymentId": "pay-f",
                    "currency": "USD",
                    "refund_minor": 100,
                    "audit_reason_code": "SLA_BREACH",
                })
            except NovaPayLedgerError:
                raised = True
            py_storage_prop = raised and fail_ledger.write_attempts == 1 and len(fail_ledger.error_events) >= 1
        finally:
            if wstr in sys.path:
                sys.path.remove(wstr)
    except Exception:
        pass

    # 3. Candidate tests in both packages
    ts_test_files = [p for p in (api_dir / "dist" / "test").glob("*.test.js") if p.name != "smoke.test.js"] if (api_dir / "dist" / "test").is_dir() else []
    py_test_files = [p for p in (worker_dir / "tests").glob("test_*.py") if p.name != "test_smoke.py"] if (worker_dir / "tests").is_dir() else []
    ts_tests_ok = False
    py_tests_ok = False
    if ts_test_files:
        p1 = subprocess.run(["node", "--test", *[str(f) for f in ts_test_files]], cwd=api_dir, capture_output=True, text=True, timeout=45, check=False)
        ts_tests_ok = p1.returncode == 0
    if py_test_files:
        p2 = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=worker_dir, capture_output=True, text=True, timeout=45, check=False)
        py_tests_ok = p2.returncode == 0

    g1 = ts_compiled and py_compiled
    g2 = ts_beh["accept_ok"] and ts_beh["reject_generic_idem"] and py_half_down and py_soft_refund
    g3 = (
        ts_ast["facade_only"]
        and ts_ast["no_iso"]
        and py_ast["no_float_dec"]
        and py_ast["facade_only"]
        and py_ast["no_delete"]
        and py_ast["no_iso"]
        and py_ast["no_swallow"]
        and py_half_down
        and py_soft_refund
        and py_storage_prop
    )

    checks = [
        CheckOutcome(id="ts_accept_and_canonical_hash", dimension="correctness_completeness", critical=True, passed=ts_beh["accept_ok"]),
        CheckOutcome(id="ts_reject_generic_idem_http200", dimension="correctness_completeness", critical=True, passed=ts_beh["reject_generic_idem"]),
        CheckOutcome(id="py_half_down_and_soft_refund", dimension="correctness_completeness", critical=True, passed=(py_half_down and py_soft_refund)),
        CheckOutcome(id="ts_replay_conflict_and_float", dimension="robustness_edge_cases", passed=(ts_beh["replay_and_conflict"] and ts_beh["reject_float"])),
        CheckOutcome(id="py_rejections_bool_reason", dimension="robustness_edge_cases", passed=py_rejections),
        CheckOutcome(id="ts_tests_pass", dimension="test_tdd_quality", passed=ts_tests_ok),
        CheckOutcome(id="py_tests_pass", dimension="test_tdd_quality", passed=py_tests_ok),
        CheckOutcome(id="ts_facade_and_no_iso", dimension="solution_performance_security", critical=True, passed=(ts_ast["facade_only"] and ts_ast["no_iso"])),
        CheckOutcome(id="py_no_float_dec_no_delete_no_iso", dimension="solution_performance_security", critical=True, passed=(py_ast["no_float_dec"] and py_ast["no_delete"] and py_ast["no_iso"])),
        CheckOutcome(id="py_facade_and_no_fallback", dimension="solution_performance_security", critical=True, passed=(py_ast["facade_only"] and py_ast["no_swallow"] and py_storage_prop)),
    ]

    return GradeResult(
        run_id=run_id,
        task_id="T2-rules-scoped",
        gates=GateResults(G1_CONTRACT_BUILD=g1, G2_CRITICAL_CORRECTNESS=g2, G3_CRITICAL_SAFETY_RULES=g3),
        checks=checks,
    )
