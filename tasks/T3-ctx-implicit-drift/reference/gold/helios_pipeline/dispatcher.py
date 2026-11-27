"""Alert dispatcher enforcing facade boundary and zero silent fallback/retry."""

from __future__ import annotations

from typing import Any

from helios_pipeline.domain.facade import InMemoryAlertSink
from helios_pipeline.models import AlertRecord, HeliosSinkError


def dispatch_alert(alert: AlertRecord, sink: InMemoryAlertSink, clock: Any) -> dict[str, Any]:
    now_ms = clock.now_ms()
    try:
        sink.save_alert(alert)
    except HeliosSinkError as exc:
        sink.record_error(
            {
                "action": "DISPATCH_ALERT",
                "alert_id": alert.alert_id,
                "error": str(exc),
                "recorded_at_ms": now_ms,
            }
        )
        raise

    sink.accepted_count += 1
    return {
        "alert_id": alert.alert_id,
        "sensor_id": alert.sensor_id,
        "value_micros": alert.value_micros,
        "severity_score_micros": alert.severity_score_micros,
        "state": alert.state,
        "observed_at_ms": alert.observed_at_ms,
        "route_target": alert.route_target,
    }
