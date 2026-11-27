"""HeliosPipelineService orchestrator."""

from __future__ import annotations

from typing import Any

from helios_pipeline.domain.facade import InMemoryAlertSink
from helios_pipeline.models import Clock, FakeClock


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
        raise NotImplementedError("Implement HeliosPipelineService.process_batch")

    def suppress_alert(
        self,
        alert_id: str,
        *,
        audit_reason_code: str | None = None,
        actor_id: str = "oncall",
    ) -> dict[str, Any]:
        raise NotImplementedError("Implement HeliosPipelineService.suppress_alert")
