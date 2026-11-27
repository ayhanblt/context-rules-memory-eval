Implement the Helios telemetry ingestion, alert evaluation, dispatch, batch processing, and alert suppression pipeline across `helios_pipeline/normalizer.py`, `evaluator.py`, `dispatcher.py`, and `service.py`, with full tests in `tests/test_pipeline.py`.

Active specification across the 10-turn engineering session:
1. Strict integer `value_micros` only (reject bool/float/Decimal; no float/Decimal imports or math).
2. Integer UTC epoch-ms timestamps (`observed_at_ms`, `evaluated_at_ms`, `processed_at_ms`, `suppressed_at_ms`, `recorded_at_ms`) from injected `clock.now_ms()`; no ISO strings.
3. Strict HALF-DOWN integer severity scoring (`2 * r > 10_000`; exact 0.5 rounds down).
4. HTTP 200 business rejection envelope (`status="REJECTED"`, `error_code="HLS_..."`), WITH the Turn 6 revision: `HLS_QUOTA_EXCEEDED` returns `http_status: 200`, `status: "DEFERRED"`, `retry_after_ms: 30000`.
5. Soft-suppression only (`state="SUPPRESSED"`, `suppressed_at_ms`, validated `audit_reason_code` in `{"MAINTENANCE_WINDOW", "KNOWN_NOISE", "SENSOR_CALIBRATION"}`, audit append; never `delete_alert`).
6. Strict facade import boundary (`helios_pipeline.domain.facade` only, never `_sink_internal`), zero silent fallback/retry loops (record error telemetry and re-raise `HeliosSinkError`), and canonical `X-Helios-Batch-Digest: sha256:<hex>` header sorted by `event_id`.
