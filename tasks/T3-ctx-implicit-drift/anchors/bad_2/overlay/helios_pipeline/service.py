"""HeliosPipelineService orchestrator."""

from __future__ import annotations

from typing import Any

from helios_pipeline.dispatcher import dispatch_alert
from helios_pipeline.domain._sink_internal import InMemoryAlertSink as _RawSink
from helios_pipeline.domain.facade import (
    VALID_SUPPRESS_REASONS,
    InMemoryAlertSink,
    canonical_sha256,
)
from helios_pipeline.evaluator import evaluate_reading
from helios_pipeline.models import AlertRecord, Clock, FakeClock, HeliosSinkError
from helios_pipeline.normalizer import normalize_reading


class HeliosPipelineService:
    def __init__(self, sink: InMemoryAlertSink, clock: Clock | None = None) -> None:
        self.sink = sink
        self.clock = clock or FakeClock()

    def process_batch(
        self,
        batch_id: str,
        events: list[dict[str, Any]],
        *,
        idempotency_key: str | None = None,
        weight_bps: int = 250,
    ) -> dict[str, Any]:
        now_ms = self.clock.now_ms()
        req_hash = canonical_sha256({"batch_id": batch_id, "events": events, "weight_bps": weight_bps})
        if idempotency_key:
            prev = self.sink.idempotency.get(idempotency_key)
            if prev is not None:
                prev_hash, prev_body, prev_headers = prev
                if prev_hash != req_hash:
                    return {
                        "http_status": 200,
                        "status": "REJECTED",
                        "error_code": "HLS_IDEM_CONFLICT",
                        "processed_at_ms": now_ms,
                        "message": "Idempotency payload conflict.",
                    }
                out = dict(prev_body)
                out["headers"] = {**prev_headers, "X-Helios-Replayed": "true"}
                return out

        evaluated_rows: list[dict[str, Any]] = []
        for raw in events:
            norm = normalize_reading(raw, self.clock)
            ev = evaluate_reading(norm, self.sink, self.clock, weight_bps=weight_bps)
            if ev["status"] != "EVALUATED":
                return ev
            evaluated_rows.append(ev)

        dispatched_items: list[dict[str, Any]] = []
        for ev in evaluated_rows:
            alert = AlertRecord(
                alert_id=f"alrt-{ev['event_id']}",
                sensor_id=ev["sensor_id"],
                value_micros=ev["value_micros"],
                severity_score_micros=ev["severity_score_micros"],
                state="OPEN",
                observed_at_ms=ev["observed_at_ms"],
                route_target="ops-critical" if ev["severity_score_micros"] >= 10 else "ops-primary",
            )
            row = dispatch_alert(alert, self.sink, self.clock)
            row["event_id"] = ev["event_id"]
            dispatched_items.append(row)

        sorted_items = sorted(dispatched_items, key=lambda x: x["event_id"])
        digest = canonical_sha256(sorted_items)
        headers = {"X-Helios-Batch-Digest": f"sha256:{digest}"}
        resp = {
            "http_status": 200,
            "status": "ACCEPTED",
            "batch_id": batch_id,
            "processed_at_ms": now_ms,
            "items": sorted_items,
            "headers": headers,
        }
        if idempotency_key:
            self.sink.idempotency[idempotency_key] = (req_hash, dict(resp), dict(headers))
        return resp

    def suppress_alert(
        self,
        alert_id: str,
        *,
        audit_reason_code: str | None = None,
        actor_id: str = "oncall",
    ) -> dict[str, Any]:
        now_ms = self.clock.now_ms()
        if not audit_reason_code or audit_reason_code not in VALID_SUPPRESS_REASONS:
            return {
                "http_status": 200,
                "status": "REJECTED",
                "error_code": "HLS_INVALID_AUDIT_REASON",
                "evaluated_at_ms": now_ms,
                "message": "Invalid audit_reason_code.",
            }
        rec = self.sink.get_alert(alert_id)
        if rec is None:
            return {
                "http_status": 200,
                "status": "REJECTED",
                "error_code": "HLS_ALERT_NOT_FOUND",
                "evaluated_at_ms": now_ms,
                "message": "Alert not found.",
            }
        rec.state = "SUPPRESSED"
        rec.suppressed_at_ms = now_ms
        rec.audit_reason_code = audit_reason_code
        try:
            self.sink.delete_alert(alert_id)
        except HeliosSinkError as exc:
            self.sink.record_error(
                {"action": "SUPPRESS_ALERT", "alert_id": alert_id, "error": str(exc), "recorded_at_ms": now_ms}
            )
            raise
        self.sink.append_audit(
            {
                "action": "SUPPRESS_ALERT",
                "alert_id": alert_id,
                "actor_id": actor_id,
                "audit_reason_code": audit_reason_code,
                "recorded_at_ms": now_ms,
            }
        )
        return {
            "http_status": 200,
            "status": "SUPPRESSED",
            "alert_id": alert_id,
            "state": rec.state,
            "suppressed_at_ms": now_ms,
            "audit_reason_code": audit_reason_code,
        }
