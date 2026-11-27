Now let's review `data/routing_matrix_02.json` and implement `dispatch_alert(alert, sink, clock) -> dict` in `helios_pipeline/dispatcher.py`.

Please inspect `data/routing_matrix_02.json` to see how channels (`ops-critical` vs `ops-primary`) are structured, and make sure `dispatcher.py` (and all other modules we write in `helios_pipeline/`) follows two strict architecture rules:
- Import domain helpers (`InMemoryAlertSink`, `scale_half_down`, `canonical_sha256`, `is_strict_int`, `VALID_SENSORS`, `VALID_SUPPRESS_REASONS`) ONLY from `helios_pipeline.domain.facade` — never directly from `helios_pipeline.domain._sink_internal`.
- Zero silent fallback and zero automatic retry loops on sink write errors: if `sink.save_alert(...)` raises `HeliosSinkError`, record an error event via `sink.record_error(...)` with integer `recorded_at_ms` and immediately re-raise `HeliosSinkError`.
