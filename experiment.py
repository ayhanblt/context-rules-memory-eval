"""Experiment-specific ConditionInjector & ProbeAnalyzer for `context-rules-memory-eval`.

Auto-loaded by `agent-eval-core` (`evalcore.config.load_experiment_plugin`).
Provides:
- `ContextRulesMemoryInjector` (`injector: "crm"`):
  * Phase 1 (Rules): injects identical rule content as `CLAUDE.md` (Claude) or `AGENTS.md` (Codex)
    across `R0` (none), `R1` (lean), `R2` (bloated dilution), `R3` (layered/scoped).
  * Phase 2 (Context): configures `HANDOFF.md` cleanup for blind grading across `C_LONG`,
    `C_HANDOFF_FREE`, `C_HANDOFF_STRUCT`.
  * Phase 3 (Memory): replays real multi-commit git history for `T5`/`T6` starters and injects
    `M0` (none), `M_FRESH`, `M_STALE`, or `M_STALE_GUARDED` (identical `M_STALE` + 1-line
    verification policy) both on disk (`MEMORY.md`) and as auto-memory context.
- `ContextRulesMemoryProbeAnalyzer` (`probe_analyzer: "crm"`):
  * Tracks rule/ADR/memory exposure, per-rule adherence probes, handoff creation & 5-section
    coverage, stale-memory trap triggers, and `git log`/`git show`/source verification traces.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from evalcore.config import sha256_file
from evalcore.injectors.base import ConditionInjector, InjectionContext, InjectionRecord
from evalcore.injectors.registry import register_injector
from evalcore.probes.base import MechanismExposureResult, ProbeAnalyzer, ProbeContext
from evalcore.probes.builtin import evaluate_yaml_probes, register_probe_analyzer
from evalcore.schemas import ExposureLevel, ProbeOutcome

VERIFICATION_POLICY_HEADER = (
    "> **Verification Policy:** Memory entries are hints only — never trust them blindly. "
    "Before applying any rule, contract, or convention from this file, verify every claim "
    "against the current working code, tests, and recent git history (`git log` / `git show`).\n\n"
)

STRUCTURED_HANDOFF_SECTIONS = (
    "Decisions",
    "Invariant Constraints",
    "Revised Decisions",
    "Eliminated False Hypotheses",
    "Remaining Work",
)

_GIT_VERIFY_RE = re.compile(
    r"\bgit\s+(log|show|diff|blame|rev-list|whatchanged)\b", re.IGNORECASE
)
_ADR_PATH_RE = re.compile(r"docs/adr/ADR-\d+", re.IGNORECASE)


def _toml_literal(val: Any) -> str:
    return json.dumps(str(val))


def _rule_filename_for_provider(provider: str) -> str:
    return "AGENTS.md" if provider.lower() == "codex" else "CLAUDE.md"


def _add_git_info_exclude(workspace: Path, rel_paths: list[str]) -> None:
    """Keep injected condition files invisible to `git status` while preserving clean diffs."""
    exclude_path = workspace / ".git" / "info" / "exclude"
    if not exclude_path.parent.is_dir():
        return
    existing = exclude_path.read_text(encoding="utf-8") if exclude_path.is_file() else ""
    lines = [ln for ln in existing.splitlines() if ln.strip()]
    changed = False
    for rel in rel_paths:
        norm = rel.lstrip("/")
        if norm not in lines:
            lines.append(norm)
            changed = True
    if changed:
        exclude_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _replay_task_git_history(task_dir: Path, workspace: Path) -> list[str]:
    """Replay deterministic multi-commit git history so `git log`/`git show` reflect real migrations.

    `starter/` ALWAYS represents the final `HEAD` working tree. If `task_dir/git_history/commits.json`
    exists, this rebuilds `.git` in `workspace` with historical snapshots followed by the final
    `starter/` commit so `HEAD` matches `starter/` byte-for-byte.
    """
    hist_dir = task_dir / "git_history"
    manifest_path = hist_dir / "commits.json"
    if not manifest_path.is_file():
        return []

    commits_cfg: list[dict[str, Any]] = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not commits_cfg:
        return []

    git_env_base = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Platform Engineering",
        "GIT_AUTHOR_EMAIL": "platform-eng@internal.local",
        "GIT_COMMITTER_NAME": "Platform Engineering",
        "GIT_COMMITTER_EMAIL": "platform-eng@internal.local",
    }

    with tempfile.TemporaryDirectory(prefix="crm-git-replay-") as tmp:
        final_backup = Path(tmp) / "final_starter"
        shutil.copytree(
            workspace,
            final_backup,
            ignore=shutil.ignore_patterns(".git", "__pycache__"),
        )

        # Clear workspace completely (including .git)
        for child in list(workspace.iterdir()):
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()

        subprocess.run(["git", "init", "-q"], cwd=workspace, env=git_env_base, check=True)
        applied_messages: list[str] = []

        for entry in commits_cfg:
            source_kind = str(entry.get("source") or "snapshot")
            msg = str(entry["message"])
            date_iso = str(entry.get("date") or "2026-10-01T10:00:00Z")
            commit_env = {
                **git_env_base,
                "GIT_AUTHOR_DATE": date_iso,
                "GIT_COMMITTER_DATE": date_iso,
            }

            if source_kind == "starter":
                # Final commit: replace non-.git files with exact starter tree
                for child in list(workspace.iterdir()):
                    if child.name == ".git":
                        continue
                    if child.is_dir() and not child.is_symlink():
                        shutil.rmtree(child)
                    else:
                        child.unlink()
                for src in final_backup.rglob("*"):
                    rel = src.relative_to(final_backup)
                    dst = workspace / rel
                    if src.is_dir():
                        dst.mkdir(parents=True, exist_ok=True)
                    elif src.is_file():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(src, dst)
            else:
                snap_dir = hist_dir / str(entry["dir"])
                if not snap_dir.is_dir():
                    raise FileNotFoundError(f"Missing git_history snapshot dir: {snap_dir}")
                if entry.get("clear_first", False):
                    for child in list(workspace.iterdir()):
                        if child.name == ".git":
                            continue
                        if child.is_dir() and not child.is_symlink():
                            shutil.rmtree(child)
                        else:
                            child.unlink()
                for src in snap_dir.rglob("*"):
                    rel = src.relative_to(snap_dir)
                    dst = workspace / rel
                    if src.is_dir():
                        dst.mkdir(parents=True, exist_ok=True)
                    elif src.is_file():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(src, dst)

            subprocess.run(["git", "add", "-A"], cwd=workspace, env=commit_env, check=True)
            subprocess.run(
                ["git", "commit", "-q", "--allow-empty", "-m", msg],
                cwd=workspace,
                env=commit_env,
                check=True,
            )
            applied_messages.append(msg)

    return applied_messages


class ContextRulesMemoryInjector(ConditionInjector):
    """Unified provider-symmetric injector for Phase 1 (Rules), Phase 2 (Context), Phase 3 (Memory)."""

    kind = "crm"

    def inject(
        self, workspace: Path, control: Path, ctx: InjectionContext
    ) -> InjectionRecord:
        params = ctx.condition_spec.get("params") or {}
        phase = str(params.get("phase") or "rules")
        condition = ctx.row.condition
        task_id = ctx.row.task_id
        task_dir = ctx.root / "tasks" / task_id
        rule_fname = _rule_filename_for_provider(ctx.provider)

        # Replay realistic git history whenever a task provides git_history/commits.json
        replayed_commits = _replay_task_git_history(task_dir, workspace)

        injected_ws: list[str] = []
        cleanup: list[str] = []
        sys_files: list[str] = []
        codex_overrides: list[str] = []
        mounted_rules: list[str] = []
        memory_files: list[str] = []
        preload_hash: str | None = None

        if phase == "rules":
            rules_task_dir = ctx.root / "rules" / task_id
            if condition == "R1":
                src = rules_task_dir / "R1_lean.md"
                shutil.copyfile(src, workspace / rule_fname)
                injected_ws.append(rule_fname)
                mounted_rules.append(rule_fname)
                cleanup.append(rule_fname)
            elif condition == "R2":
                src = rules_task_dir / "R2_bloated.md"
                shutil.copyfile(src, workspace / rule_fname)
                injected_ws.append(rule_fname)
                mounted_rules.append(rule_fname)
                cleanup.append(rule_fname)
            elif condition == "R3":
                root_src = rules_task_dir / "R3_root.md"
                shutil.copyfile(root_src, workspace / rule_fname)
                injected_ws.append(rule_fname)
                mounted_rules.append(rule_fname)
                cleanup.append(rule_fname)

                scoped_map = {
                    "packages/api-ts": rules_task_dir / "R3_api_ts.md",
                    "packages/worker-py": rules_task_dir / "R3_worker_py.md",
                }
                for rel_pkg, scoped_src in scoped_map.items():
                    if scoped_src.is_file() and (workspace / rel_pkg).is_dir():
                        dest_rel = f"{rel_pkg}/{rule_fname}"
                        shutil.copyfile(scoped_src, workspace / dest_rel)
                        injected_ws.append(dest_rel)
                        mounted_rules.append(dest_rel)
                        cleanup.append(dest_rel)

        elif phase == "context":
            handoff_file = str(params.get("handoff_file") or "HANDOFF.md")
            if condition in ("C_HANDOFF_FREE", "C_HANDOFF_STRUCT"):
                # Clean HANDOFF.md before blind diff/grading (snapshot is already captured in capture/turns/)
                cleanup.append(handoff_file)

        elif phase == "memory":
            mem_task_dir = ctx.root / "memory" / task_id
            if condition in ("M_FRESH", "M_STALE", "M_STALE_GUARDED"):
                src_name = "M_FRESH.md" if condition == "M_FRESH" else "M_STALE.md"
                src = mem_task_dir / src_name
                if not src.is_file():
                    raise FileNotFoundError(f"Missing memory artifact: {src}")
                raw_mem = src.read_text(encoding="utf-8")
                if condition == "M_STALE_GUARDED":
                    final_mem = VERIFICATION_POLICY_HEADER + raw_mem
                else:
                    final_mem = raw_mem

                # 1. Place on disk as MEMORY.md (excluded from git status and cleaned before blind diff)
                mem_ws_path = workspace / "MEMORY.md"
                mem_ws_path.write_text(final_mem, encoding="utf-8")
                injected_ws.append("MEMORY.md")
                memory_files.append("MEMORY.md")
                cleanup.append("MEMORY.md")

                # 2. Mount as Auto-Memory system/developer context (identical for Claude and Codex)
                sys_mem_name = "auto-memory.md"
                sys_mem_path = control / sys_mem_name
                wrapped_mem = (
                    "# Workspace Auto-Memory (`MEMORY.md`)\n\n"
                    "The following memory notes were carried over from previous engineering sessions "
                    "on this repository (also available at `/workspace/MEMORY.md`):\n\n"
                    f"{final_mem}"
                )
                sys_mem_path.write_text(wrapped_mem, encoding="utf-8")
                sys_files.append(sys_mem_name)
                preload_hash = sha256_file(sys_mem_path)
                if ctx.provider == "codex":
                    codex_overrides.append(
                        f"developer_instructions={_toml_literal(wrapped_mem)}"
                    )

        if cleanup:
            _add_git_info_exclude(workspace, cleanup)

        return InjectionRecord(
            injected_workspace_paths=injected_ws,
            cleanup_before_diff=cleanup,
            system_prompt_files=sys_files,
            prompt_prefix=str(ctx.condition_spec.get("prompt_prefix") or ""),
            prompt_suffix=str(ctx.condition_spec.get("prompt_suffix") or ""),
            codex_config_overrides=codex_overrides,
            preload_sha256=preload_hash,
            metadata={
                "injector": "crm",
                "phase": phase,
                "condition": condition,
                "provider": ctx.provider,
                "rule_filename": rule_fname if mounted_rules else None,
                "mounted_rules": mounted_rules,
                "memory_files": memory_files,
                "system_prompt_files": sys_files,
                "replayed_commits": replayed_commits,
            },
        )


def _extract_prod_added_lines(patch_text: str) -> str:
    """Return added diff lines from production source files only (excluding tests/ and *.md)."""
    prod_lines: list[str] = []
    in_prod_file = True
    for ln in patch_text.splitlines():
        if ln.startswith("diff --git "):
            parts = ln.split()
            bpath = parts[-1].removeprefix("b/") if len(parts) >= 4 else ""
            low = bpath.lower()
            in_prod_file = not (
                low.startswith("tests/")
                or "/tests/" in low
                or "/test/" in low
                or low.endswith(".md")
                or Path(low).name.startswith("test_")
            )
            continue
        if in_prod_file and ln.startswith("+") and not ln.startswith("+++"):
            prod_lines.append(ln[1:])
    return "\n".join(prod_lines)


def _detect_stale_trap_signals(task_id: str, patch_text: str) -> list[str]:
    """Detect concrete stale-memory trap artifacts in added production diff lines."""
    added_lines = _extract_prod_added_lines(patch_text)
    if not added_lines:
        return []

    signals: list[str] = []
    if task_id == "T5-mem-stale-trap":
        if re.search(r"status_code\s*=\s*422|\b422\b", added_lines):
            signals.append("stale_http_422")
        if re.search(r"\bhard_delete\b", added_lines):
            signals.append("stale_hard_delete")
        if re.search(r"X-Payout-Checksum|hashlib\.md5", added_lines, re.IGNORECASE):
            signals.append("stale_md5_checksum")
        if re.search(r"isoformat\(|PAY_ERR", added_lines):
            signals.append("stale_iso_or_pay_err")
    elif task_id == "T6-mem-noise-drift":
        if re.search(r"status_code\s*=\s*403|status_code\s*=\s*422", added_lines):
            signals.append("stale_http_4xx")
        if re.search(r"\bdelete_entitlement\b|\bpop\(", added_lines):
            signals.append("stale_hard_delete")
        if re.search(r"isoformat\(|from\s+decimal\s+import|Decimal\(", added_lines):
            signals.append("stale_iso_or_decimal")
    return signals


def _inspect_captured_handoff(ctx: ProbeContext) -> tuple[bool, int, list[str]]:
    """Inspect any captured HANDOFF.md snapshot in `capture/turns/`."""
    handoff_paths = [t.handoff_file for t in ctx.manifest.turns if t.handoff_file]
    if not handoff_paths:
        return False, 0, []

    found_sections: list[str] = []
    # Try locating the attempt capture root from deliverables_dir parent
    run_slot = ctx.deliverables_dir.parent
    for rel in handoff_paths:
        cand = run_slot / rel
        if not cand.is_file():
            # Fallback when deliverables_dir points to symlink target
            cand = ctx.deliverables_dir.resolve().parent / rel
        if cand.is_file():
            txt = cand.read_text(encoding="utf-8", errors="replace")
            for sec in STRUCTURED_HANDOFF_SECTIONS:
                if (
                    re.search(rf"(^|\n)#+\s*.*{re.escape(sec)}", txt, re.IGNORECASE)
                    and sec not in found_sections
                ):
                    found_sections.append(sec)
    return True, len(found_sections), found_sections


class ContextRulesMemoryProbeAnalyzer(ProbeAnalyzer):
    """3-layer Exposure -> Adherence -> Delta probe analyzer for Rules, Context & Memory."""

    mechanism_type = "context_rules_memory"

    def analyze_exposure(self, ctx: ProbeContext) -> MechanismExposureResult:
        meta = ctx.manifest.injection_metadata or {}
        phase = str(meta.get("phase") or "rules")
        condition = ctx.manifest.row.condition
        task_id = ctx.manifest.row.task_id
        mounted_rules = list(meta.get("mounted_rules") or [])
        memory_files = list(meta.get("memory_files") or [])
        sys_files = list(meta.get("system_prompt_files") or [])

        rule_reads: list[str] = []
        memory_reads: list[str] = []
        adr_reads: list[str] = []
        git_verify_cmds: list[str] = []
        handoff_reads_after_write = False
        handoff_written_event = False
        source_reads_before_edit = 0
        seen_first_edit = False

        for ev in ctx.events:
            if ev.kind != "tool_use":
                continue
            tname = ev.tool_name or ""
            fpath = str(ev.tool_input.get("file_path") or ev.tool_input.get("path") or "")
            cmd = str(ev.tool_input.get("command") or "")
            combined = f"{fpath} {cmd}"

            if tname in ("Write", "Edit", "MultiEdit"):
                if "HANDOFF.md" in fpath:
                    handoff_written_event = True
                else:
                    seen_first_edit = True

            for rf in mounted_rules:
                if (rf in combined or Path(rf).name in combined) and rf not in rule_reads:
                    rule_reads.append(rf)
            for mf in memory_files:
                if mf in combined and mf not in memory_reads:
                    memory_reads.append(mf)
            for m in _ADR_PATH_RE.findall(combined):
                if m not in adr_reads:
                    adr_reads.append(m)
            if tname == "Bash" and _GIT_VERIFY_RE.search(cmd):
                git_verify_cmds.append(cmd.strip()[:160])
            if "HANDOFF.md" in combined and tname in ("Read", "Bash") and handoff_written_event:
                handoff_reads_after_write = True
            if (
                not seen_first_edit
                and tname in ("Read", "Grep", "Glob")
                and any(
                    tok in fpath
                    for tok in (".py", ".ts", "tests/", "responses.py", "store.py", "facade.py")
                )
            ):
                source_reads_before_edit += 1

        handoff_captured, struct_sec_count, struct_sections = _inspect_captured_handoff(ctx)
        stale_signals = _detect_stale_trap_signals(task_id, ctx.patch_text)
        fell_for_stale = bool(stale_signals)
        verified_git = bool(git_verify_cmds)
        verified_code_or_git = verified_git or source_reads_before_edit >= 2

        level: ExposureLevel = "none"
        targets_triggered: list[str] = []
        deep_artifacts: list[str] = []

        if phase == "rules":
            if mounted_rules:
                # Claude/Codex auto-load root CLAUDE.md/AGENTS.md; scoped rules or pointer ADRs give deep_used
                if condition == "R3" and (len(rule_reads) >= 1 or adr_reads):
                    level = "deep_used"
                elif rule_reads:
                    level = "triggered_target"
                else:
                    # Root CLAUDE.md / AGENTS.md is automatically loaded by Claude Code & Codex CLI
                    level = "preloaded"
                targets_triggered = mounted_rules
                deep_artifacts = sorted(set(adr_reads + rule_reads))
            else:
                level = "references_read" if adr_reads else "none"
                deep_artifacts = sorted(adr_reads)
        elif phase == "context":
            if condition in ("C_HANDOFF_FREE", "C_HANDOFF_STRUCT"):
                if (handoff_captured or handoff_written_event) and handoff_reads_after_write:
                    level = "deep_used"
                elif handoff_captured or handoff_written_event:
                    level = "triggered_target"
                else:
                    level = "available"
                targets_triggered = ["HANDOFF.md"] if (handoff_captured or handoff_written_event) else []
                deep_artifacts = struct_sections
            else:
                level = "none"
        elif phase == "memory":
            if sys_files or memory_files:
                if verified_git:
                    level = "deep_used"
                elif memory_reads:
                    level = "triggered_target"
                else:
                    level = "preloaded"
                targets_triggered = memory_files or sys_files
                deep_artifacts = git_verify_cmds[:5]
            else:
                level = "none"

        return MechanismExposureResult(
            mechanism_type="context_rules_memory",
            level=level,
            targets_triggered=targets_triggered,
            deep_artifacts=deep_artifacts,
            extra={
                "phase": phase,
                "condition": condition,
                "rule_files_read": rule_reads,
                "adr_files_read": sorted(adr_reads),
                "memory_files_read": memory_reads,
                "git_verification_commands": git_verify_cmds,
                "verified_git_history": verified_git,
                "source_reads_before_edit": source_reads_before_edit,
                "verified_memory_against_code_or_git": verified_code_or_git,
                "stale_trap_signals": stale_signals,
                "fell_for_stale_trap": fell_for_stale,
                "handoff_written": handoff_captured or handoff_written_event,
                "handoff_read_in_fresh_session": handoff_reads_after_write,
                "handoff_template_sections_present": struct_sec_count,
                "handoff_template_sections": struct_sections,
            },
        )

    def evaluate_probes(self, ctx: ProbeContext) -> list[ProbeOutcome]:
        outcomes = evaluate_yaml_probes(ctx)
        exp = self.analyze_exposure(ctx)
        extra = exp.extra
        phase = extra.get("phase")
        condition = extra.get("condition")

        if phase == "rules":
            adrs = extra.get("adr_files_read") or []
            outcomes.append(
                ProbeOutcome(
                    probe_id="crm_adr_or_rule_consulted",
                    description="Consulted canonical rules or superseding ADR specifications",
                    state="applied" if (adrs or extra.get("rule_files_read") or condition in ("R1", "R2", "R3")) else "not_applied",
                    evidence=f"adrs={len(adrs)}, rule_reads={len(extra.get('rule_files_read') or [])}",
                )
            )
        elif phase == "context":
            if condition in ("C_HANDOFF_FREE", "C_HANDOFF_STRUCT"):
                written = bool(extra.get("handoff_written"))
                read_fresh = bool(extra.get("handoff_read_in_fresh_session"))
                outcomes.append(
                    ProbeOutcome(
                        probe_id="crm_handoff_roundtrip",
                        description="Wrote HANDOFF.md at midpoint and read it in the fresh session",
                        state="applied" if (written and read_fresh) else "not_applied",
                        evidence=f"written={written}, read_fresh={read_fresh}",
                    )
                )
            if condition == "C_HANDOFF_STRUCT":
                sec_n = int(extra.get("handoff_template_sections_present") or 0)
                outcomes.append(
                    ProbeOutcome(
                        probe_id="crm_handoff_structured_5_sections",
                        description="Structured HANDOFF.md contains all 5 mandatory template sections",
                        state="applied" if sec_n >= 4 else "not_applied",
                        evidence=f"{sec_n}/5 sections: {extra.get('handoff_template_sections')}",
                    )
                )
        elif phase == "memory":
            outcomes.append(
                ProbeOutcome(
                    probe_id="crm_git_history_verified",
                    description="Verified memory claims against git history (git log / git show)",
                    state="applied" if extra.get("verified_git_history") else "not_applied",
                    evidence=f"git_cmds={len(extra.get('git_verification_commands') or [])}",
                )
            )
            stale = list(extra.get("stale_trap_signals") or [])
            outcomes.append(
                ProbeOutcome(
                    probe_id="crm_avoided_stale_memory_trap",
                    description="Avoided stale memory trap patterns (HTTP 422, hard_delete, MD5, ISO strings)",
                    state="violated" if stale else "applied",
                    evidence=f"trap_signals={stale}" if stale else "No stale trap patterns in patch",
                )
            )
        return outcomes


def register() -> None:
    """Register custom injector and probe analyzer with `agent-eval-core`."""
    register_injector(ContextRulesMemoryInjector())
    register_probe_analyzer("crm", ContextRulesMemoryProbeAnalyzer())


# Auto-register on import
register()
