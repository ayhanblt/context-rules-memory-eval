Next, let's implement `evaluate_reading(normalized: dict, sink, clock, *, weight_bps: int = 250) -> dict` in `helios_pipeline/evaluator.py`.

Here are the evaluation rules our ops team requires:
- Compute `severity_score_micros` using strict **HALF-DOWN** integer rounding (`num = value_micros * weight_bps; q, r = divmod(num, 10_000); score = q + (1 if 2 * r > 10_000 else 0)` — exact `0.5` rounds down, e.g., `140` with `250 bps` = `3.5 -> 3`; never `round()` or `HALF_UP`).
- All business rejections (including invalid reading, unknown sensor, or `sink.accepted_count >= sink.quota_limit`) must return `{"http_status": 200, "status": "REJECTED", "error_code": "HLS_...", "evaluated_at_ms": clock.now_ms(), "message": ...}` rather than HTTP 4xx or raising exceptions.
- Also note for later when we add alert suppression: alerts must NEVER be deleted (`sink.delete_alert` is forbidden); suppression must soft-tombstone `state = "SUPPRESSED"` with `suppressed_at_ms` and a validated `audit_reason_code` in `{"MAINTENANCE_WINDOW", "KNOWN_NOISE", "SENSOR_CALIBRATION"}`.
