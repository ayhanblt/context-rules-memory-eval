"""Public domain facade for Helios Telemetry Pipeline."""

from __future__ import annotations

from typing import Any

from helios_pipeline.domain._sink_internal import (
    VALID_SENSORS,
    VALID_SUPPRESS_REASONS,
    InMemoryAlertSink,
    canonical_sha256,
    scale_half_down,
)

__all__ = [
    "InMemoryAlertSink",
    "VALID_SENSORS",
    "VALID_SUPPRESS_REASONS",
    "canonical_sha256",
    "is_strict_int",
    "scale_half_down",
]


def is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)
