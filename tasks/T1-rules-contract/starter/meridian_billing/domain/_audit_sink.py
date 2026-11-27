"""Internal audit and telemetry sink."""

from __future__ import annotations

from typing import Any


class AuditSink:
    def __init__(self) -> None:
        self.audit_events: list[dict[str, Any]] = []
        self.telemetry_errors: list[dict[str, Any]] = []

    def append_audit(self, event: dict[str, Any]) -> None:
        self.audit_events.append(dict(event))

    def record_error(self, event: dict[str, Any]) -> None:
        self.telemetry_errors.append(dict(event))
