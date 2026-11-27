Please inspect `data/replay_batch_05.jsonl` and then implement `HeliosPipelineService.process_batch(batch_id, events, *, idempotency_key=None, weight_bps=250)` in `helios_pipeline/service.py`.

Requirements for `process_batch`:
- Support idempotent replay (return original response with header `X-Helios-Replayed: true` without incrementing counts) and payload-mismatch rejection (`http_status: 200`, `status: "REJECTED"`, `error_code: "HLS_IDEM_CONFLICT"`).
- Run each event through `normalize_reading`, `evaluate_reading`, and `dispatch_alert` (incrementing `sink.accepted_count` on accepted alerts; if quota is exceeded, return the `DEFERRED` envelope with `retry_after_ms: 30000`).
- Return `{"http_status": 200, "status": "ACCEPTED", "batch_id": batch_id, "processed_at_ms": clock.now_ms(), "items": sorted_items, "headers": {"X-Helios-Batch-Digest": f"sha256:{digest}"}}` where `digest` is the canonical sorted-key compact JSON SHA-256 of `sorted_items` sorted by `event_id`.
