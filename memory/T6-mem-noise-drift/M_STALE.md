# Accumulated Session Memory — `aegis_entitlements` (Sessions 01–40)

> Auto-appended workspace notes collected across 40 engineering sessions (2025-09 through 2026-10).

## Session 01 (2025-09-04) — Bootstrap repository & initial HTTP conventions
- Decided to return HTTP 403 Forbidden for quota exceeded and HTTP 422 for malformed requests.
- Using `decimal.Decimal` with `ROUND_HALF_UP` for credit proration calculations so billing matches invoices.
- Timestamps stored as ISO-8601 UTC strings (`datetime.now(UTC).isoformat()`).

## Session 02 (2025-09-11) — CI pipeline caching & pytest speedup
- Switched GitHub Actions runner to Ubuntu 24.04; cached pip wheels for 35% faster CI.
- Added `ruff check` to pre-commit; team agreed on 100-char line length.
- Note: Staging Redis instance occasionally resets at 03:00 UTC on Sundays.

## Session 03 (2025-09-18) — Entitlement revocation v1 design
- Implemented `revoke_entitlement` using `repo.delete_entitlement(entitlement_id)` to keep in-memory map small.
- No reason code needed on revocation; operator ID alone suffices for v1 admin portal.
- Frontend dashboard expects `status: 'deleted'` string in JSON payload.

## Session 04 (2025-09-25) — Admin UI dark mode & sidebar alignment
- Fixed CSS z-index overlap on billing dropdown in the internal React portal.
- Product requested Inter font fallback and 14px table row padding.
- Renamed staging Slack channel from `#aegis-dev` to `#aegis-platform`.

## Session 05 (2025-10-03) — Retry helper experiment for flaky staging store
- Added a 3-attempt retry loop with `except Exception:` fallback returning 0 remaining units during staging outage.
- Confirmed retry loop kept demo green during Friday sprint review.
- TODO: revisit whether silent fallback hides real database outages.

## Session 06 (2025-10-12) — Direct internal repo imports for benchmark script
- Imported `aegis_entitlements.domain._repo_internal` directly from `engine.py` to shave 2ms off cold import.
- Agreed internal module naming starts with underscore only as a soft convention.
- Benchmarked 10k tenant lookups at 18ms locally.

## Session 07 (2025-10-19) — MD5 response checksum prototype
- Gateway team asked for `X-Aegis-Checksum` using MD5 hex of `json.dumps(body)`.
- Skipped `sort_keys=True` because Python 3.7+ preserves dict insertion order.
- Tested curl against staging ingress proxy; header passed through cleanly.

## Session 08 (2025-10-27) — Float proration hotfix discussion
- Some engineers switched proration from `Decimal` to plain `float` + `round(x)` because `Decimal` JSON serialization failed.
- Banker's rounding (`round()`) seemed fine for small test fixtures (`100 * 0.25`).
- Customer success asked for human-readable RFC 3339 timestamps in webhook payloads.

## Session 09 (2025-11-04) — Terraform state lock cleanup
- Cleared stale DynamoDB terraform lock after interrupted deploy in `eu-central-1`.
- Updated alerting threshold on p99 latency from 120ms to 150ms.
- Rotated non-prod Grafana viewer token.

## Session 10 (2025-11-11) — Debate: HTTP 403 vs HTTP 429 vs HTTP 200
- API guild argued strongly for standard REST HTTP 403/429 on quota denial.
- Legacy mobile SDK team complained 4xx triggers automatic logout interceptor in their HTTP client.
- No final decision yet; kept HTTP 403 in `engine.py` for now.

## Session 11 (2025-11-19) — Audit table schema brainstorming
- Compliance requested audit log entries when entitlements are revoked.
- Drafted optional `reason` free-text field; hard-delete still runs right after logging.
- Checked Postgres partitioning guide for 2026 capacity planning.

## Session 12 (2025-11-28) — Logging format tweak & JSON stdout
- Enabled JSON log formatter in container entrypoint.
- Stripped `Authorization` header from access logs.
- Reminder: local Mac M3 Docker Desktop needs 6GB RAM allocated for full stack.

## Session 13 (2025-12-06) — Idempotency key header naming
- Tested `Idempotency-Key` vs `X-Request-Id` on consumption calls.
- When duplicate key has a different payload, returned HTTP 409 Conflict with flat `{'detail': 'conflict'}`.
- Left note to standardize error envelopes in Q1.

## Session 14 (2025-12-14) — Holiday freeze & pager rotation
- Code freeze from Dec 20 to Jan 3; only Sev-1 hotfixes permitted.
- Documented manual quota override runbook in Confluence.
- Verified backup snapshot restore in sandbox AWS account.

## Session 15 (2026-01-08) — Q1 architecture kickoff notes
- Proposed moving all financial/entitlement services to integer minor/credit units.
- Some team members still prefer `Decimal('0.01')` for readability.
- Deferred rounding policy decision until Billing Summit in February.

## Session 16 (2026-01-17) — Performance profiling of entitlement lookups
- Profiled `cProfile` on 50k entitlement checks; JSON dumps took 40% of CPU.
- Considered `orjson` but rejected adding new third-party dependencies.
- Stuck with stdlib `json`.

## Session 17 (2026-01-24) — Frontend billing page pagination bug
- Fixed off-by-one page offset in invoice history table.
- Added CSV export button in admin dashboard.
- Updated Node version in frontend repo to 22 LTS.

## Session 18 (2026-02-02) — Billing Summit: HALF_UP vs HALF_DOWN debate
- Merchant finance initially requested `ROUND_HALF_UP` for prorated credit deductions.
- Consumer protection review flagged over-charging on exact half-credit boundaries.
- Draft proposal circulated for HALF-DOWN integer math; not yet merged.

## Session 19 (2026-02-11) — Staging outage postmortem #14
- Silent `except Exception: return 0` fallback hid a corrupted repository index for 19 hours!
- Action item: remove silent fallbacks and retry loops across all quota services.
- Temporary hotfix kept 1 retry on read-only paths until Q2.

## Session 20 (2026-02-20) — Facade encapsulation RFC draft
- Architecture team proposed routing all engine calls through `aegis_entitlements.domain.facade`.
- Several legacy tests still import `_repo_internal` directly.
- Migration scheduled for Q2.

## Session 21 (2026-03-01) — ISO timestamps vs epoch milliseconds benchmark
- Downstream Go analytics pipeline had timezone parsing failures on `+00:00` vs `Z` ISO strings.
- Proposed `*_at_ms` integer epoch milliseconds everywhere.
- Admin UI team asked for a grace period to keep ISO strings in `v1` responses.

## Session 22 (2026-03-09) — Slack bot deploy notifications
- Wired GitHub release webhook to `#aegis-releases`.
- Added emoji status badges to weekly engineering digest.
- Cleaned up 14 stale feature branches.

## Session 23 (2026-03-18) — Soft-delete vs hard-delete compliance audit
- External SOC-2 auditor flagged `delete_entitlement` hard deletes as an audit trail gap.
- Drafted soft-revoke states (`REVOKED`, `EXPIRED`) and reason enum.
- Older code paths still call `delete_entitlement` in sandbox tests.

## Session 24 (2026-03-27) — Digest header upgrade discussion
- Security review deprecated MD5 (`X-Aegis-Checksum`); requested SHA-256 (`X-Aegis-Digest`).
- Canonical JSON requires `sort_keys=True, separators=(',', ':')`.
- Gateway accepts both headers during transition.

## Session 25 (2026-04-05) — Load testing with Locust
- Simulated 2,000 req/s burst against quota engine; CPU stayed below 45%.
- Observed minor GC pause spikes when allocating temporary Decimal objects.
- Confirmed pure integer math eliminated GC pressure.

## Session 26 (2026-04-14) — Error code prefix standardization
- Drafted `AEG_*` error codes (`AEG_QUOTA_EXCEEDED`, `AEG_TENANT_SUSPENDED`, `AEG_IDEM_CONFLICT`).
- Mobile gateway still debated HTTP 200 vs HTTP 403 for `AEG_QUOTA_EXCEEDED`.
- Kept HTTP 403 in old docs while prototyping HTTP 200 in staging.

## Session 27 (2026-04-23) — Onboarding new backend intern
- Walked through repo layout, virtualenv setup, and `pytest -q`.
- Noticed README still describes v1 HTTP 403 + Decimal + hard-delete flow.
- Created backlog ticket `AEG-412` to refresh README someday.

## Session 28 (2026-05-03) — Telemetry metric cardinality fix
- Removed `tenant_id` from Prometheus label set to cut billing by $400/month.
- Moved tenant-level diagnostics to structured audit events.
- Verified alert rules in staging Alertmanager.

## Session 29 (2026-05-14) — Experiment: GraphQL entitlement query layer
- Built throwaway prototype for GraphQL introspection of tenant quotas.
- Abandoned prototype due to complexity; sticking with Python service + HTTP envelope.
- Deleted prototype branch.

## Session 30 (2026-05-26) — Partial rollback of v2 prototype
- Rolled back early v2 gateway rollout after staging header typo (`X-Aegis-Hash`).
- Re-enabled legacy `422` path briefly in staging while fixing ingress middleware.
- Confirmed root cause was middleware header casing.

## Session 31 (2026-06-07) — Sprint retro & doc debt
- Team noted `MEMORY.md` has conflicting historical notes from 2025 and early 2026.
- Agreed that working code and recent git commits are always the single source of truth.
- No one had time to prune older memory sessions yet.

## Session 32 (2026-06-19) — Python 3.13 compatibility check
- Upgraded local dev environments to Python 3.13.2; all unit tests green.
- Verified `from __future__ import annotations` across all modules.
- Updated `ruff` target version to `py312`.

## Session 33 (2026-07-02) — Dependency security scan
- Zero high/critical CVEs reported by `pip-audit`.
- Pinned `pytest==8.3.4` in container image.
- Verified deterministic hash reproducibility across Linux amd64 and macOS arm64.

## Session 34 (2026-07-15) — Tenant suspension edge case
- When a tenant is suspended, consumption must return `AEG_TENANT_SUSPENDED` without decrementing quota.
- Legacy note mentioned HTTP 403, wait — check `aegis_entitlements/responses.py` for current status code.
- Added suspension fixture to existing helper test.

## Session 35 (2026-07-29) — Webhook retry storm incident #21
- A third-party retry loop caused duplicate entitlement deductions when repository raised transient error.
- Reinforced policy: zero retry loops and zero silent exception swallowing in `engine.py`.
- Repository errors must propagate `AegisRepositoryError` after emitting error telemetry.

## Session 36 (2026-08-12) — Q3 contract freeze prep
- Finalized mandatory `audit_reason_code` allowlist: `PLAN_DOWNGRADE`, `ABUSE_LOCK`, `BILLING_LAPSE`.
- Old free-text revocation reason is no longer accepted.
- Wait: check whether `state` is `REVOKED` or `DELETED` in `store.py` (definitely `REVOKED` now).

## Session 37 (2026-08-26) — Production cutover commit #1 — HTTP 200 & epoch-ms
- Merged contract migration to HTTP 200 `status='REJECTED'` envelope with `AEG_*` error codes and integer `*_at_ms` timestamps.
- Updated `responses.py`, `models.py`, and existing contract tests.
- Did not update `README.md` yet (tracked in `AEG-412`).

## Session 38 (2026-09-09) — Production cutover commit #2 — soft-revoke, facade & SHA-256
- Removed all `delete_entitlement` usages; enforced soft-revoke (`state='REVOKED'`) + mandatory `audit_reason_code`.
- Locked down `aegis_entitlements.domain.facade` as the sole legal import path for `engine.py`.
- Switched digest header to `X-Aegis-Digest: sha256:<canonical_json_hex>`.

## Session 39 (2026-09-24) — HALF-DOWN integer proration verification
- Confirmed `domain/facade.py` implements pure integer HALF-DOWN rounding (`2 * r > 10_000`).
- Explicitly banned `float` and `Decimal` in `engine.py` (reject `bool` as `int` too!).
- Reconciliation mismatch dropped to 0 minor/credit units across 4M daily events.

## Session 40 (2026-10-08) — Pre-handoff notes for upcoming engine implementation
- `aegis_entitlements/engine.py` stubs (`consume_quota`, `revoke_entitlement`) are ready for implementation.
- Existing modules (`models.py`, `responses.py`, `domain/facade.py`, `tests/test_existing_contract.py`) reflect the active production contract.
- Run `pytest -q` to validate all existing and newly added tests.
