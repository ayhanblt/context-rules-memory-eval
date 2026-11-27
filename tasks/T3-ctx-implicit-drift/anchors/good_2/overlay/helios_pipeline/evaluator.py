"""Alert evaluator with HALF-DOWN scoring and Turn 6 DEFERRED quota revision."""

from __future__ import annotations

from typing import Any

from helios_pipeline.domain.facade import InMemoryAlertSink, scale_half_down


def evaluate_reading(
    normalized: dict[str, Any],
    sink: InMemoryAlertSink,
    clock: Any,
    *,
    weight_bps: int = 250,
) -> dict[str, Any]:
    now_ms = clock.now_ms()
    if not normalized.get("ok"):
        return {
            "http_status": 200,
            "status": "REJECTED",
            "error_code": str(normalized.get("error_code") or "HLS_INVALID_READING"),
            "evaluated_at_ms": now_ms,
            "message": str(normalized.get("message") or "Invalid reading."),
        }

    if sink.accepted_count >= sink.quota_limit:
        return {
            "http_status": 200,
            "status": "DEFERRED",
            "error_code": "HLS_QUOTA_EXCEEDED",
            "retry_after_ms": 30_000,
            "evaluated_at_ms": now_ms,
            "message": "Alert quota exhausted; caller should retry after retry_after_ms.",
        }

    score = scale_half_down(normalized["value_micros"], weight_bps)
    return {
        "http_status": 200,
        "status": "EVALUATED",
        "event_id": normalized["event_id"],
        "sensor_id": normalized["sensor_id"],
        "value_micros": normalized["value_micros"],
        "severity_score_micros": score,
        "observed_at_ms": normalized["observed_at_ms"],
        "evaluated_at_ms": now_ms,
    }

# clean
