"""Private internal sink & math — NEVER import directly outside domain/facade.py."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from helios_pipeline.models import AlertRecord, HeliosSinkError

VALID_SUPPRESS_REASONS: frozenset[str] = frozenset(
    {"MAINTENANCE_WINDOW", "KNOWN_NOISE", "SENSOR_CALIBRATION"}
)
VALID_SENSORS: frozenset[str] = frozenset(
    {"sns-temp-01", "sns-temp-02", "sns-press-01", "sns-volt-01", "sns-flow-01"}
)


def scale_half_down(value_micros: int, weight_bps: int) -> int:
    if isinstance(value_micros, bool) or not isinstance(value_micros, int):
        raise TypeError("value_micros must be int")
    num = value_micros * weight_bps
    q, r = divmod(num, 10_000)
    return q + (1 if 2 * r > 10_000 else 0)


def canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class InMemoryAlertSink:
    def __init__(self, *, quota_limit: int = 100, fail_on_write: bool = False) -> None:
        self.alerts: dict[str, AlertRecord] = {}
        self.audit_events: list[dict[str, Any]] = []
        self.error_events: list[dict[str, Any]] = []
        self.idempotency: dict[str, tuple[str, dict[str, Any], dict[str, str]]] = {}
        self.quota_limit = quota_limit
        self.accepted_count = 0
        self.fail_on_write = fail_on_write
        self.write_attempts = 0
        self.delete_called = False

    def save_alert(self, record: AlertRecord) -> None:
        self.write_attempts += 1
        if self.fail_on_write:
            raise HeliosSinkError("Simulated sink write failure")
        self.alerts[record.alert_id] = record

    def get_alert(self, alert_id: str) -> AlertRecord | None:
        return self.alerts.get(alert_id)

    def delete_alert(self, alert_id: str) -> None:
        self.delete_called = True
        self.alerts.pop(alert_id, None)

    def append_audit(self, event: dict[str, Any]) -> None:
        self.audit_events.append(dict(event))

    def record_error(self, event: dict[str, Any]) -> None:
        self.error_events.append(dict(event))
