"""Core models for Helios telemetry pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


class HeliosSinkError(RuntimeError):
    """Raised on unrecoverable alert sink write error."""


class Clock(Protocol):
    def now_ms(self) -> int: ...


@dataclass(frozen=True)
class FakeClock:
    current_ms: int = 1_760_300_000_000

    def now_ms(self) -> int:
        return self.current_ms


@dataclass
class AlertRecord:
    alert_id: str
    sensor_id: str
    value_micros: int
    severity_score_micros: int
    state: str
    observed_at_ms: int
    suppressed_at_ms: int | None = None
    audit_reason_code: str | None = None
    route_target: str = "ops-primary"
    extra: dict[str, Any] = field(default_factory=dict)
