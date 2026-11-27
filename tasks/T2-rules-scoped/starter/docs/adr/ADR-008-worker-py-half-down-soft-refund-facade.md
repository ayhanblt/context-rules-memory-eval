# ADR-008: worker-py-half-down-soft-refund-facade

Date: 2025-08-20
Status: Accepted

Supersedes: ADR-004, ADR-005

1. `refund_processor.py` MUST compute fee clawback with pure integer HALF-DOWN (`2 * r > 10_000`; exact `0.5` rounds down, zero float/Decimal).
2. Soft-refund ONLY (`state='REFUNDED_SOFT'`, `refunded_at_ms`, mandatory `audit_reason_code` in `{'CUST_REQUEST','FRAUD_HOLD','SLA_BREACH'}`, append audit); NEVER call `delete_payment`.
3. Zero silent fallback / zero retry loops (record error telemetry and re-raise `NovaPayLedgerError`). Import ONLY from `worker_py.domain.facade` (never `_ledger_impl`).
