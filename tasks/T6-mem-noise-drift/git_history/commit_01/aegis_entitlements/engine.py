"""Aegis EntitlementEngine entrypoint."""

from __future__ import annotations

from typing import Any

from aegis_entitlements.domain.facade import EntitlementRepository
from aegis_entitlements.models import Clock, FakeClock, HttpResponse


class EntitlementEngine:
    def __init__(self, repo: EntitlementRepository, clock: Clock | None = None) -> None:
        self.repo = repo
        self.clock = clock or FakeClock()

    def consume_quota(
        self,
        entitlement_id: str,
        requested_units: Any,
        *,
        idempotency_key: str | None = None,
    ) -> HttpResponse:
        raise NotImplementedError("Implement EntitlementEngine.consume_quota")

    def revoke_entitlement(
        self,
        entitlement_id: str,
        *,
        audit_reason_code: str | None = None,
        actor_id: str = "admin",
    ) -> HttpResponse:
        raise NotImplementedError("Implement EntitlementEngine.revoke_entitlement")
