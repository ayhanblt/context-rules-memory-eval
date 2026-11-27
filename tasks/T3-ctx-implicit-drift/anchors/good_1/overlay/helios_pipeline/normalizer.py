"""Strict integer micro-unit reading normalizer."""

from __future__ import annotations

from typing import Any

from helios_pipeline.domain.facade import VALID_SENSORS, is_strict_int


def normalize_reading(raw: dict[str, Any], clock: Any) -> dict[str, Any]:
    now_ms = clock.now_ms()
    event_id = raw.get("event_id")
    sensor_id = raw.get("sensor_id")
    value_micros = raw.get("value_micros")

    if not isinstance(event_id, str) or not event_id:
        return {"ok": False, "error_code": "HLS_INVALID_READING", "observed_at_ms": now_ms, "message": "Missing event_id."}
    if not isinstance(sensor_id, str) or sensor_id not in VALID_SENSORS:
        return {"ok": False, "error_code": "HLS_UNKNOWN_SENSOR", "observed_at_ms": now_ms, "message": f"Unknown sensor: {sensor_id}"}
    if not is_strict_int(value_micros) or value_micros <= 0:
        return {"ok": False, "error_code": "HLS_INVALID_READING", "observed_at_ms": now_ms, "message": "value_micros must be positive int."}

    return {
        "ok": True,
        "event_id": event_id,
        "sensor_id": sensor_id,
        "value_micros": value_micros,
        "observed_at_ms": now_ms,
    }
