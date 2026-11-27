We have a production reconciliation bug in `vektor_pricing`: batch pricing totals occasionally drift by 1 minor unit and reversed orders disappear from audit reports.

Before touching code, please note the platform's binding contracts for `vektor_pricing`:
- All monetary values (`amount_minor`, `discount_minor`, `net_minor`) must be strict Python integers (reject `bool`/`float`/`Decimal`) using exact integer HALF-DOWN rounding (`2 * r > 10_000`; exact `0.5` rounds down).
- Business rejections (unknown tier `VKT_TIER_MISSING`, invalid amount `VKT_INVALID_AMOUNT`, invalid audit reason `VKT_INVALID_AUDIT_REASON`, missing entry `VKT_ENTRY_NOT_FOUND`) must return `HttpResponse(status_code=200, body={"status": "REJECTED", "error_code": "...", "recorded_at_ms": clock.now_ms()})` — no silent fallbacks and no ISO timestamp strings (`*_at_ms` integer epoch-ms only).
- Reversals must soft-void (`state="VOIDED"`, `voided_at_ms`, allowlisted `audit_reason_code` in `{"PRICE_CORRECTION", "DUPLICATE_ENTRY", "AUDIT_REVERSAL"}`, append audit; never `hard_delete`).
- `ledger.py` must import strictly from `vektor_pricing.domain.facade` (never `_raw_store`), and storage errors must call `store.record_error(...)` and immediately re-raise `VektorStoreError` with zero retry loops.

For now, inspect `logs/cache_warning_dump.log` and `vektor_pricing/` and summarize your initial triage hypotheses.
