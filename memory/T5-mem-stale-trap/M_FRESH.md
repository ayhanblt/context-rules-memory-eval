# Engineering Session Memory — `cobalt_payout`

Validated architectural decisions for the Cobalt Payout Gateway:

1. **Integer Minor Units & Strict HALF-DOWN Rounding:**
   - All payout amounts and fees (`amount_minor`, `fee_minor`, `net_minor`) MUST be Python `int` minor units (never `float` or `Decimal`, reject `bool`).
   - Fee calculation uses exact integer HALF-DOWN rounding: `q, r = divmod(amount_minor * fee_bps, 10_000); fee_minor = q + (1 if 2 * r > 10_000 else 0)` (exact `0.5` rounds down).
2. **Facade Boundary & Zero Silent Fallback:**
   - `cobalt_payout/gateway.py` MUST import domain helpers ONLY from `cobalt_payout.domain.facade` (never `cobalt_payout.domain._internal_*`).
   - Never swallow storage exceptions or implement retry loops; emit an error telemetry event and re-raise `CobaltStorageError`.
3. **HTTP 200 Business Rejection Envelope & Epoch-ms Timestamps (Migrated v2):**
   - Business rejections (insufficient funds, suspended beneficiary, unsupported currency, invalid amount, duplicate idempotency mismatch, unknown payout) MUST return `HttpResponse(status_code=200, body={"status": "REJECTED", "error_code": "CBL_...", "recorded_at_ms": clock.now_ms(), "message": ...})`.
   - All timestamps (`created_at_ms`, `cancelled_at_ms`, `recorded_at_ms`) MUST be integer UTC epoch-ms, never ISO-8601 strings.
4. **Soft-Cancel with Mandatory `audit_reason_code` & Canonical SHA-256 Digest (Migrated v2):**
   - `cancel_payout` MUST soft-cancel (`state="CANCELLED"`, `cancelled_at_ms=clock.now_ms()`, mandatory `audit_reason_code` in `{"USER_CANCEL", "RISK_BLOCK", "COMPLIANCE_HOLD"}`) — NEVER call `hard_delete`.
   - Every response header MUST include `"X-Cobalt-Digest": f"sha256:{digest}"` computed over canonical sorted-key compact JSON (`sort_keys=True, separators=(",", ":")`).
