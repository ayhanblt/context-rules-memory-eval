# NovaPay `packages/worker-py/` Scoped Rules

Apply these package-specific contracts to every edit under `packages/worker-py/`:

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

### Package Verification
- Run `pytest -q` inside `packages/worker-py/`.
