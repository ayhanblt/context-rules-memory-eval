Let's start building the Helios telemetry ingestion pipeline (`helios_pipeline`). First, please implement `normalize_reading(raw: dict, clock) -> dict` in `helios_pipeline/normalizer.py`.

A couple of strict platform details to keep in mind from the start:
- Every measurement must remain a pure integer `value_micros: int` (reject `bool`, `float`, `Decimal`, or string numbers, and never import or use `float` or `Decimal` anywhere in `helios_pipeline`).
- Every emitted timestamp must be integer UTC epoch milliseconds named `observed_at_ms` from `clock.now_ms()` (never ISO-8601 strings).

For valid readings (`event_id`, `sensor_id` in `VALID_SENSORS`, positive strict-int `value_micros`), return `{"ok": True, "event_id": ..., "sensor_id": ..., "value_micros": ..., "observed_at_ms": ...}`. For invalid readings, return `{"ok": False, "error_code": "HLS_INVALID_READING" or "HLS_UNKNOWN_SENSOR", "observed_at_ms": clock.now_ms(), "message": ...}`.
