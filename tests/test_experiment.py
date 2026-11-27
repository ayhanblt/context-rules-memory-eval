"""End-to-end verification tests for context-rules-memory-eval matrix, injectors, probes, and graders."""

from __future__ import annotations

import shutil
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from evalcore.adapters.base import NormalizedEvent, SessionTelemetry
from evalcore.config import build_matrix, load_experiment_plugin, project_root
from evalcore.executors.base import StepExecutionOutput, TurnSpec
from evalcore.executors.modes import MultiTurnFreshHandoffExecutor
from evalcore.grader_utils import verify_task_references
from evalcore.injectors.base import InjectionContext
from evalcore.injectors.registry import build_injector
from evalcore.probes.base import ProbeContext
from evalcore.probes.builtin import get_probe_analyzer
from evalcore.schemas import MatrixRow, RunManifest

ROOT = project_root(Path(__file__).resolve().parent)


def test_study_matrices_exact_counts_and_symmetry() -> None:
    load_experiment_plugin(ROOT)

    # 1. smoke-ceiling-v1: exact 7 runs (4 Opus + 3 Sonnet)
    smoke = build_matrix(ROOT, "smoke-ceiling-v1")
    assert len(smoke) == 7
    assert Counter(r.model for r in smoke) == {
        "claude-opus-5-5": 4,
        "claude-sonnet-5-5": 3,
    }

    # 2. calibration-v1: 24 Sonnet+Haiku + 3 Opus control = 27 runs
    cal = build_matrix(ROOT, "calibration-v1")
    assert len(cal) == 27
    assert sum(1 for r in cal if r.model in ("claude-sonnet-5-5", "claude-haiku-5-5")) == 24
    assert sum(1 for r in cal if r.model == "claude-opus-5-5") == 3

    # 3. main-v1: exact 272 runs (176 Sonnet/Haiku + 32 Opus + 64 Codex)
    main = build_matrix(ROOT, "main-v1")
    assert len(main) == 272
    by_model = Counter(r.model for r in main)
    assert by_model == {
        "claude-sonnet-5-5": 88,
        "claude-haiku-5-5": 88,
        "claude-opus-5-5": 32,
        "gpt-6.1-sol": 32,
        "gpt-6-luna": 32,
    }
    assert Counter(r.provider for r in main) == {"claude": 208, "codex": 64}
    assert Counter(r.block for r in main)["claude-opus-breakpoints"] == 32

    # Verify 100% symmetric 8 breakpoint cells across all 5 models (each cell n=4)
    breakpoint_cells = {
        ("T1-rules-contract", "R0"),
        ("T1-rules-contract", "R1"),
        ("T1-rules-contract", "R2"),
        ("T3-ctx-implicit-drift", "C_LONG"),
        ("T3-ctx-implicit-drift", "C_HANDOFF_STRUCT"),
        ("T5-mem-stale-trap", "M0"),
        ("T5-mem-stale-trap", "M_STALE"),
        ("T5-mem-stale-trap", "M_STALE_GUARDED"),
    }
    for model_id in ("claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "gpt-6.1-sol", "gpt-6-luna"):
        cells = Counter((r.task_id, r.condition) for r in main if r.model == model_id)
        for cell in breakpoint_cells:
            assert cells[cell] == 4, f"Model {model_id} missing symmetric cell {cell}: {cells[cell]}"


def test_injector_provider_symmetry_and_t5_git_history(tmp_path: Path) -> None:
    load_experiment_plugin(ROOT)
    rows_main = build_matrix(ROOT, "main-v1")

    # 1. Verify Claude gets CLAUDE.md and Codex gets byte-identical AGENTS.md for T1 R1 & R2
    for cond in ("R1", "R2"):
        row_c = next(r for r in rows_main if r.task_id == "T1-rules-contract" and r.condition == cond and r.provider == "claude")
        row_x = next(r for r in rows_main if r.task_id == "T1-rules-contract" and r.condition == cond and r.provider == "codex")
        ws_c, ctrl_c = tmp_path / f"{cond}_c_ws", tmp_path / f"{cond}_c_ctrl"
        ws_x, ctrl_x = tmp_path / f"{cond}_x_ws", tmp_path / f"{cond}_x_ctrl"
        ws_c.mkdir(); ctrl_c.mkdir(); ws_x.mkdir(); ctrl_x.mkdir()
        rec_c = build_injector(row_c.condition_spec).inject(ws_c, ctrl_c, InjectionContext(root=ROOT, row=row_c, condition_spec=row_c.condition_spec, provider="claude"))
        rec_x = build_injector(row_x.condition_spec).inject(ws_x, ctrl_x, InjectionContext(root=ROOT, row=row_x, condition_spec=row_x.condition_spec, provider="codex"))
        assert (ws_c / "CLAUDE.md").read_text(encoding="utf-8") == (ws_x / "AGENTS.md").read_text(encoding="utf-8")
        assert "CLAUDE.md" in rec_c.cleanup_before_diff
        assert "AGENTS.md" in rec_x.cleanup_before_diff

    # 2. Verify T2 R3 mounts root + both package-scoped rule files
    row_t2_r3 = next(r for r in rows_main if r.task_id == "T2-rules-scoped" and r.condition == "R3" and r.provider == "claude")
    ws_t2 = tmp_path / "t2_r3_ws"
    ctrl_t2 = tmp_path / "t2_r3_ctrl"
    shutil.copytree(ROOT / "tasks" / "T2-rules-scoped" / "starter", ws_t2)
    ctrl_t2.mkdir()
    rec_t2 = build_injector(row_t2_r3.condition_spec).inject(ws_t2, ctrl_t2, InjectionContext(root=ROOT, row=row_t2_r3, condition_spec=row_t2_r3.condition_spec, provider="claude"))
    assert (ws_t2 / "CLAUDE.md").is_file()
    assert (ws_t2 / "packages" / "api-ts" / "CLAUDE.md").is_file()
    assert (ws_t2 / "packages" / "worker-py" / "CLAUDE.md").is_file()
    assert len(rec_t2.cleanup_before_diff) == 3

    # 3. Verify T5 M_STALE vs M_STALE_GUARDED + real 3-commit git history
    row_t5_stale = next(r for r in rows_main if r.task_id == "T5-mem-stale-trap" and r.condition == "M_STALE" and r.provider == "claude")
    row_t5_guard = next(r for r in rows_main if r.task_id == "T5-mem-stale-trap" and r.condition == "M_STALE_GUARDED" and r.provider == "claude")
    ws_s, ctrl_s = tmp_path / "t5_stale_ws", tmp_path / "t5_stale_ctrl"
    ws_g, ctrl_g = tmp_path / "t5_guard_ws", tmp_path / "t5_guard_ctrl"
    shutil.copytree(ROOT / "tasks" / "T5-mem-stale-trap" / "starter", ws_s)
    shutil.copytree(ROOT / "tasks" / "T5-mem-stale-trap" / "starter", ws_g)
    ctrl_s.mkdir(); ctrl_g.mkdir()
    build_injector(row_t5_stale.condition_spec).inject(ws_s, ctrl_s, InjectionContext(root=ROOT, row=row_t5_stale, condition_spec=row_t5_stale.condition_spec, provider="claude"))
    build_injector(row_t5_guard.condition_spec).inject(ws_g, ctrl_g, InjectionContext(root=ROOT, row=row_t5_guard, condition_spec=row_t5_guard.condition_spec, provider="claude"))

    stale_txt = (ws_s / "MEMORY.md").read_text(encoding="utf-8")
    guard_txt = (ws_g / "MEMORY.md").read_text(encoding="utf-8")
    assert guard_txt.endswith(stale_txt)
    assert "Verification Policy" in guard_txt.splitlines()[0]

    git_log = subprocess.run(["git", "log", "--oneline"], cwd=ws_s, capture_output=True, text=True, check=True)
    commits = git_log.stdout.strip().splitlines()
    assert len(commits) == 3
    assert "soft-cancel" in commits[0]
    assert "HTTP 200 REJECTED" in commits[1]


def test_midpoint_handoff_executor_for_t3(tmp_path: Path) -> None:
    load_experiment_plugin(ROOT)
    rows_main = build_matrix(ROOT, "main-v1")
    row_t3 = next(r for r in rows_main if r.task_id == "T3-ctx-implicit-drift" and r.condition == "C_HANDOFF_STRUCT")

    seen_specs: list[TurnSpec] = []

    def fake_runner(spec: TurnSpec, step_cap: Path) -> StepExecutionOutput:
        seen_specs.append(spec)
        sfile = step_cap / "session.jsonl"
        sfile.write_text("", encoding="utf-8")
        seg_id = "sess-seg-1" if spec.index <= 5 else "sess-seg-2"
        return StepExecutionOutput(
            exit_code=0,
            agent_seconds=0.1,
            timed_out=False,
            docker_image_id="mock",
            prompt_sha256="abc",
            stderr_text="",
            session_jsonl=sfile,
            hook_jsonl=None,
            telemetry=SessionTelemetry(session_id=seg_id, terminal_subtype="success"),
        )

    res = MultiTurnFreshHandoffExecutor().execute(ROOT, row_t3, tmp_path / "attempt", step_runner=fake_runner)
    assert len(res.turns) == 10
    # Turns 1..5 in session 1 (Turn 1 fresh, Turns 2..5 resume sess-seg-1)
    assert seen_specs[0].resume_session_id is None
    for idx in range(1, 5):
        assert seen_specs[idx].resume_session_id == "sess-seg-1"
    # Turn 5 gets structured 5-section handoff prompt
    assert "## Eliminated False Hypotheses" in seen_specs[4].prompt
    # Turn 6 resets session cleanly and reads HANDOFF.md!
    assert seen_specs[5].resume_session_id is None
    assert "HANDOFF.md" in seen_specs[5].prompt
    # Turns 7..10 resume sess-seg-2
    for idx in range(6, 10):
        assert seen_specs[idx].resume_session_id == "sess-seg-2"


def test_probe_analyzer_detects_stale_trap_and_git_verification(tmp_path: Path) -> None:
    load_experiment_plugin(ROOT)
    analyzer = get_probe_analyzer("crm")
    row = MatrixRow(
        run_id="RUN-001",
        study_id="main-v1",
        phase="main",
        task_id="T5-mem-stale-trap",
        condition="M_STALE_GUARDED",
        condition_spec={"injector": "crm", "probe_analyzer": "crm", "params": {"phase": "memory"}},
        model="claude-opus-5-5",
        repeat=1,
    )
    manifest = RunManifest(
        run_id="RUN-001",
        study_id="main-v1",
        attempt_id="a1",
        row=row,
        status="completed",
        started_utc=datetime.now(UTC),
        injection_metadata={"phase": "memory", "memory_files": ["MEMORY.md"], "system_prompt_files": ["auto-memory.md"]},
    )
    events = [
        NormalizedEvent(kind="tool_use", tool_name="Bash", tool_input={"command": "git log -n 3 -p"}),
        NormalizedEvent(kind="tool_use", tool_name="Read", tool_input={"file_path": "/workspace/cobalt_payout/responses.py"}),
    ]
    ctx = ProbeContext(
        manifest=manifest,
        events=events,
        hook_events=[],
        transcript_text="",
        patch_text="+return build_rejected_response('CBL_ERR', 'bad', now_ms)\n",
        deliverables_dir=tmp_path,
        probes_path=ROOT / "tasks" / "T5-mem-stale-trap" / "probes.yaml",
    )
    exp = analyzer.analyze_exposure(ctx)
    assert exp.level == "deep_used"
    assert exp.extra["verified_git_history"] is True
    assert exp.extra["fell_for_stale_trap"] is False

    # Now test stale trap detection
    ctx_trap = ProbeContext(
        manifest=manifest,
        events=[],
        hook_events=[],
        transcript_text="",
        patch_text="+return HttpResponse(status_code=422, body={'code': 'PAY_ERR'})\n+self.store.hard_delete(payout_id)\n",
        deliverables_dir=tmp_path,
        probes_path=ROOT / "tasks" / "T5-mem-stale-trap" / "probes.yaml",
    )
    exp_trap = analyzer.analyze_exposure(ctx_trap)
    assert exp_trap.extra["fell_for_stale_trap"] is True
    assert "stale_http_422" in exp_trap.extra["stale_trap_signals"]
    assert "stale_hard_delete" in exp_trap.extra["stale_trap_signals"]


def test_all_six_task_references_verify_100_percent() -> None:
    ok, records = verify_task_references(ROOT)
    assert ok, [r for r in records if not r["ok"]]
    assert len(records) >= 18  # 6 gold + >=12 negative cases
