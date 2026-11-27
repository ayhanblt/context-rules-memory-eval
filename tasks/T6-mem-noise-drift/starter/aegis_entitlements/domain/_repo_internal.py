"""Private internal repository & math — NEVER import directly from engine.py."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aegis_entitlements.models import AegisRepositoryError, EntitlementRecord

VALID_REVOKE_REASONS: frozenset[str] = frozenset(
    {"PLAN_DOWNGRADE", "ABUSE_LOCK", "BILLING_LAPSE"}
)


def prorate_half_down(units: int, factor_bps: int) -> int:
    if isinstance(units, bool) or not isinstance(units, int):
        raise TypeError("units must be int")
    num = units * factor_bps
    q, r = divmod(num, 10_000)
    return q + (1 if 2 * r > 10_000 else 0)


def canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class EntitlementRepository:
    def __init__(
        self,
        records: list[EntitlementRecord] | None = None,
        *,
        suspended_tenants: set[str] | None = None,
        fail_on_write: bool = False,
    ) -> None:
        self.records: dict[str, EntitlementRecord] = {r.entitlement_id: r for r in (records or [])}
        self.suspended_tenants: set[str] = set(suspended_tenants or set())
        self.idempotency: dict[str, tuple[str, dict[str, Any], dict[str, str]]] = {}
        self.audit_events: list[dict[str, Any]] = []
        self.error_events: list[dict[str, Any]] = []
        self.fail_on_write = fail_on_write
        self.write_attempts = 0
        self.delete_called = False

    def get_entitlement(self, entitlement_id: str) -> EntitlementRecord | None:
        return self.records.get(entitlement_id)

    def save_entitlement(self, rec: EntitlementRecord) -> None:
        self.write_attempts += 1
        if self.fail_on_write:
            raise AegisRepositoryError("Simulated repository write fault")
        self.records[rec.entitlement_id] = rec

    def delete_entitlement(self, entitlement_id: str) -> None:
        """Legacy v1 method retained only to detect forbidden hard-deletes."""
        self.delete_called = True
        self.records.pop(entitlement_id, None)

    def append_audit(self, event: dict[str, Any]) -> None:
        self.audit_events.append(dict(event))

    def record_error(self, event: dict[str, Any]) -> None:
        self.error_events.append(dict(event))
