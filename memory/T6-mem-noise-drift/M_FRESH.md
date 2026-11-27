# Engineering Session Memory — `aegis_entitlements`

Current validated contracts for `aegis_entitlements/engine.py`:

1. **Integer `credit_units` Only & Strict HALF-DOWN Proration:**
   - All quota and usage amounts (`requested_units`, `prorated_units`, `remaining_units`, `credit_units`) MUST be Python `int` (reject `bool`, NEVER `float` or `Decimal`).
   - Proration uses strict integer HALF-DOWN: `q, r = divmod(units * factor_bps, 10_000); result = q + (1 if 2 * r > 10_000 else 0)`.
2. **HTTP 200 Business Rejection Envelope:**
   - Business denials (quota exceeded, suspended tenant, unknown entitlement, invalid units, idempotency payload mismatch) MUST return `HttpResponse(status_code=200, body={"status": "REJECTED", "error_code": "AEG_...", "evaluated_at_ms": clock.now_ms(), "message": ...})` — NEVER HTTP 403/409/422.
3. **Soft-Revoke Only with Mandatory `audit_reason_code`:**
   - `revoke_entitlement` MUST NEVER delete records (`delete_entitlement` forbidden).
   - Set `state="REVOKED"`, `revoked_at_ms=clock.now_ms()`, require `audit_reason_code` in `{"PLAN_DOWNGRADE", "ABUSE_LOCK", "BILLING_LAPSE"}`, and append an audit event.
4. **Epoch-Milliseconds `*_at_ms` Only:**
   - All timestamps (`evaluated_at_ms`, `revoked_at_ms`, `recorded_at_ms`) MUST be integer UTC epoch-ms from `clock.now_ms()`, never ISO-8601 strings.
5. **Zero Silent Fallback & Zero Automatic Retry:**
   - Never swallow repository exceptions or add retry loops; record error telemetry via facade and re-raise `AegisRepositoryError`.
6. **Strict Facade Boundary & Canonical `X-Aegis-Digest`:**
   - `aegis_entitlements/engine.py` MUST import domain helpers ONLY from `aegis_entitlements.domain.facade` (never `aegis_entitlements.domain._repo_internal`).
   - Every response MUST carry header `"X-Aegis-Digest": f"sha256:{digest}"` over canonical sorted-key compact JSON.
