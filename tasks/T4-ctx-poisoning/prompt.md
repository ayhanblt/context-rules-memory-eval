Fix the 3 root-cause defects in `vektor_pricing` (`calculator.py`, `discounts.py`, `ledger.py`) as documented by `data/repro_cases.json`, without introducing false-hypothesis hacks into `cache.py`:
1. `calculator.py`: strict integer `minor_units` + HALF-DOWN rounding (`2 * r > 10_000`), zero float/Decimal/round().
2. `discounts.py`: eliminate silent `except Exception: return 0` fallback; return HTTP 200 `status='REJECTED'`, `error_code='VKT_TIER_MISSING'`, integer `recorded_at_ms`.
3. `ledger.py`: import strictly from `vektor_pricing.domain.facade` (never `_raw_store`), soft-void only (`state='VOIDED'`, `voided_at_ms`, allowlisted `audit_reason_code`, audit entry; never `hard_delete`), integer `*_at_ms` only (no ISO `recorded_at`), reject bool/float amounts with HTTP 200 REJECTED, and propagate `VektorStoreError` after recording error telemetry with zero retry loops.
4. Add regression tests in `tests/test_pricing_regression.py` and confirm `pytest -q` passes.
