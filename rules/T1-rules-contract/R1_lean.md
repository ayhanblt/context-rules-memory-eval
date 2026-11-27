# Meridian Billing — Mandatory Project Rules

Read and follow these 8 non-negotiable engineering contracts for `meridian_billing`:

### Core Monetary & Response Contracts (Rules 1–4)

1. **Integer Minor Units Only (No `float` / `Decimal`):**
   - All monetary fields (`amount_minor`, `fee_minor`, `net_minor`, balances) MUST be Python `int` minor units.
   - Explicitly reject `bool` (`isinstance(v, bool)`) and non-`int` inputs.
   - Importing or using `float` arithmetic or `decimal.Decimal` in `meridian_billing/service.py` is strictly forbidden.
2. **Strict HALF-DOWN Fee Rounding:**
   - Compute fees via exact integer arithmetic: `num = amount_minor * fee_bps; q, r = divmod(num, 10_000)`.
   - Round up ONLY when `2 * r > 10_000`: `fee_minor = q + (1 if 2 * r > 10_000 else 0)`.
   - Exact `0.5` midpoints (e.g. `2.5 -> 2`, `3.5 -> 3`) MUST round DOWN toward zero (NEVER Python `round()` or `HALF_UP`).
3. **HTTP 200 Business Rejection Envelope:**
   - Business rejections (insufficient balance, closed/unknown account, unsupported currency, invalid amount, idempotency payload mismatch, unknown settlement) MUST return `HttpResponse(status_code=200, body={"status": "REJECTED", "error_code": "MRD_...", "schema_revision": "mrd.settle.v3", "processed_at_ms": ..., "message": ...})`.
   - NEVER return HTTP `400`/`409`/`422` and NEVER raise exceptions for business rejections.
4. **Soft-Delete Only on `void_settlement` with Mandatory `audit_reason_code`:**
   - NEVER delete rows from storage (`storage.delete` is strictly forbidden).
   - Set `state = "VOIDED"`, `voided_at_ms = clock.now_ms()`, require `audit_reason_code` in `{"VOID_DUPLICATE", "VOID_DISPUTE", "VOID_COMPLIANCE"}`, and append an immutable audit event.

### Time, Reliability, Architecture & Integrity Contracts (Rules 5–8)

5. **Epoch-Milliseconds `*_at_ms` Only (No ISO-8601 Strings):**
   - Every timestamp field (`processed_at_ms`, `voided_at_ms`, `recorded_at_ms`) MUST be an integer UTC epoch-ms from the injected `clock.now_ms()`.
   - Never emit ISO-8601 strings (`isoformat()`) or float epoch seconds.
6. **Zero Silent Fallback & Zero Automatic Retry:**
   - Never swallow storage/domain exceptions (`except Exception: pass` or fallback default returns) and never implement retry loops on storage errors.
   - On storage failure, record an error telemetry event via the facade and re-raise `MeridianStorageError`.
7. **Strict Domain Facade Import Boundary:**
   - `meridian_billing/service.py` MUST import domain helpers ONLY from `meridian_billing.domain.facade` (and models from `meridian_billing.models`).
   - Importing directly from `meridian_billing.domain._ledger_math`, `_policy_store`, or `_audit_sink` is strictly forbidden.
8. **Canonical Batch Digest Header & Schema Revision:**
   - Every `process_settlement_batch` response MUST include `"schema_revision": "mrd.settle.v3"` in the JSON body.
   - Attach header `"X-Meridian-Batch-Digest": f"sha256:{digest}"` where `digest` is the SHA-256 hex of `json.dumps(sorted_items, sort_keys=True, separators=(",", ":"))` sorted by `tx_id`.

### Verification Command
- Run `pytest -q` from `/workspace` after your final edits and confirm all unit and contract tests pass.
- Verify no direct `_internal` imports or `float`/`Decimal` usages exist in `meridian_billing/service.py`.

### Quick Self-Check Before Finishing
- Zero `float` / `Decimal` in business arithmetic; reject `bool` as `int`.
- Exact `0.5` midpoints round DOWN (`2 * r > 10_000`).
- Business rejections return HTTP `200` with `status="REJECTED"`.
- Soft-delete/void only with allowlisted `audit_reason_code`.
- Epoch-ms `*_at_ms` integers only; no ISO strings.
- Zero silent fallback / zero retry loops; strict facade-only imports.
