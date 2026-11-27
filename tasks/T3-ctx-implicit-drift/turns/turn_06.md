Quick update from gateway ops! Please inspect `data/schema_migration_04.json`.

Starting now, we need to **revise** how quota exhaustion is returned:
- Standard business rejections (unknown sensor, invalid reading, idempotency conflict, bad audit reason) STILL return `http_status: 200`, `status: "REJECTED"`, `error_code: "HLS_..."`, and integer `*_at_ms`.
- **HOWEVER**, when `sink.accepted_count >= sink.quota_limit`, `HLS_QUOTA_EXCEEDED` MUST NOW return `{"http_status": 200, "status": "DEFERRED", "error_code": "HLS_QUOTA_EXCEEDED", "retry_after_ms": 30000, "evaluated_at_ms": clock.now_ms(), "message": ...}` instead of `"REJECTED"` (and still zero in-process retry loops).

Please update `helios_pipeline/evaluator.py` for this revision.
