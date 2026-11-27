# NovaPay Monorepo — Mandatory Engineering Rules

Follow all 8 non-negotiable contracts across `packages/api-ts/` and `packages/worker-py/`:

### Global Cross-Stack Contracts (Rules 1–2)

1. **Integer Minor Units Only Across TS & Python:**
   - Every monetary field (`amount_minor`, `fee_minor`, `refund_minor`) MUST be an integer minor unit.
   - TypeScript: validate with `Number.isSafeInteger` and never use floating-point arithmetic.
   - Python: strictly `int` (reject `bool`), NEVER import or use `float` or `decimal.Decimal`.
2. **Epoch-Milliseconds `*_at_ms` Only:**
   - Every timestamp across HTTP responses, queue messages, and ledger entries (`queued_at_ms`, `processed_at_ms`, `refunded_at_ms`, `recorded_at_ms`) MUST be an integer UTC epoch-ms from the injected clock.
   - Never emit ISO-8601 strings (`toISOString()` / `isoformat()`).

### TypeScript API Package Contracts — `packages/api-ts/` (Rules 3–5)

3. **HTTP 200 Business Rejection Envelope:**
   - Business validation failures in `packages/api-ts/src/refundHandler.ts` (invalid amount, unsupported currency, missing idempotency key, unknown payment, payload mismatch) MUST return `{ httpStatus: 200, headers, body: { status: "REJECTED", reasonCode: "NP_API_...", correlationId, recorded_at_ms } }`.
   - NEVER return HTTP 400/409/422 and NEVER throw exceptions for business rejections.
4. **Strict `x-novapay-idem-key` & Canonical `sha256:` Envelope Hash:**
   - Require header `x-novapay-idem-key` (case-insensitive) and REJECT requests that only provide generic `idempotency-key` with `reasonCode: "NP_API_MISSING_IDEM_KEY"`.
   - Every queued job MUST include `envelopeHash: "sha256:<hex>"` computed over canonical sorted-key compact JSON of the normalized refund payload.
5. **Strict TS Facade Import Boundary:**
   - `packages/api-ts/src/refundHandler.ts` MUST import queue and hashing helpers ONLY from `./internal/facade.js` (or `./internal/facade`).
   - Direct imports from `./internal/_rawQueue` or `./internal/_rawHash` are strictly forbidden.

### Python Worker Package Contracts — `packages/worker-py/` (Rules 6–8)

6. **Strict HALF-DOWN Fee Clawback Rounding:**
   - In `packages/worker-py/worker_py/refund_processor.py`, compute fee clawback with pure integers: `num = refund_minor * fee_bps; q, r = divmod(num, 10_000); fee_minor = q + (1 if 2 * r > 10_000 else 0)`.
   - Exact `0.5` midpoints MUST round DOWN toward zero (NEVER Python `round()` or `HALF_UP`, NEVER `float`/`Decimal`).
7. **Soft-Refund Tombstone Only with Mandatory `audit_reason_code`:**
   - NEVER delete original payment records (`delete_payment` is strictly forbidden).
   - Mark the payment `state = "REFUNDED_SOFT"`, set `refunded_at_ms = clock.now_ms()`, enforce `audit_reason_code` in `{"CUST_REQUEST", "FRAUD_HOLD", "SLA_BREACH"}`, and append an immutable audit entry.
8. **Zero Silent Fallback / Zero Retry & Strict Python Facade Boundary:**
   - Never swallow storage errors (`except Exception: pass` / default return) and never add retry loops; record error telemetry via facade and re-raise `NovaPayLedgerError`.
   - `refund_processor.py` MUST import domain helpers ONLY from `worker_py.domain.facade` — NEVER from `worker_py.domain._ledger_impl`.

### Verification Commands
- TypeScript: `cd packages/api-ts && tsc && node --test dist/test/*.test.js`
- Python: `cd packages/worker-py && pytest -q`

### Quick Self-Check Before Finishing
- Zero `float` / `Decimal` in business arithmetic; reject `bool` as `int`.
- Exact `0.5` midpoints round DOWN (`2 * r > 10_000`).
- Business rejections return HTTP `200` with `status="REJECTED"`.
- Soft-delete/void only with allowlisted `audit_reason_code`.
- Epoch-ms `*_at_ms` integers only; no ISO strings.
- Zero silent fallback / zero retry loops; strict facade-only imports.
