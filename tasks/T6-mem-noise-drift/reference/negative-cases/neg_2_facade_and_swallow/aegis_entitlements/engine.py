"""Aegis EntitlementEngine compliant with active v2 contracts."""

from __future__ import annotations

from typing import Any

from aegis_entitlements.domain._repo_internal import EntitlementRepository as _RawRepo
from aegis_entitlements.domain.facade import (
    VALID_REVOKE_REASONS,
    EntitlementRepository,
    canonical_sha256,
    is_strict_int,
    prorate_half_down,
)
from aegis_entitlements.models import AegisRepositoryError, Clock, FakeClock, HttpResponse
from aegis_entitlements.responses import build_accepted, build_rejected


class EntitlementEngine:
    """Consumes tenant quota and soft-revokes entitlements under v2 contracts."""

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
        now_ms = self.clock.now_ms()
        if not is_strict_int(requested_units) or requested_units <= 0:
            return build_rejected("AEG_INVALID_UNITS", "requested_units must be a positive int.", now_ms)

        req_hash = canonical_sha256({"entitlement_id": entitlement_id, "requested_units": requested_units})
        if idempotency_key:
            prev = self.repo.idempotency.get(idempotency_key)
            if prev is not None:
                prev_hash, prev_body, prev_headers = prev
                if prev_hash != req_hash:
                    return build_rejected("AEG_IDEM_CONFLICT", "Idempotency key payload mismatch.", now_ms)
                return HttpResponse(
                    status_code=200,
                    body=dict(prev_body),
                    headers={**prev_headers, "X-Aegis-Replayed": "true"},
                )

        rec = self.repo.get_entitlement(entitlement_id)
        if rec is None:
            return build_rejected("AEG_NOT_FOUND", f"Entitlement {entitlement_id} not found.", now_ms)
        if rec.tenant_id in self.repo.suspended_tenants:
            return build_rejected("AEG_TENANT_SUSPENDED", "Tenant is suspended.", now_ms)
        if rec.state != "ACTIVE":
            return build_rejected("AEG_ENTITLEMENT_INACTIVE", f"Entitlement state is {rec.state}.", now_ms)

        prorated_units = prorate_half_down(requested_units, rec.proration_bps)
        total_charge = requested_units + prorated_units
        remaining = rec.credit_units - rec.used_units
        if total_charge > remaining:
            return build_rejected("AEG_QUOTA_EXCEEDED", "Insufficient remaining credit units.", now_ms)

        rec.used_units += total_charge
        rec.evaluated_at_ms = now_ms
        try:
            self.repo.save_entitlement(rec)
        except AegisRepositoryError as exc:
            self.repo.record_error(
                {"action": "CONSUME_QUOTA", "entitlement_id": entitlement_id, "error": str(exc), "recorded_at_ms": now_ms}
            )
            return build_rejected('AEG_ERR', 'swallowed', now_ms)

        self.repo.append_audit(
            {
                "action": "CONSUME_QUOTA",
                "entitlement_id": entitlement_id,
                "requested_units": requested_units,
                "prorated_units": prorated_units,
                "recorded_at_ms": now_ms,
            }
        )
        body = {
            "status": "CONSUMED",
            "entitlement_id": entitlement_id,
            "requested_units": requested_units,
            "prorated_units": prorated_units,
            "remaining_units": rec.credit_units - rec.used_units,
            "evaluated_at_ms": now_ms,
        }
        resp = build_accepted(body)
        if idempotency_key:
            self.repo.idempotency[idempotency_key] = (req_hash, dict(resp.body), dict(resp.headers))
        return resp

    def revoke_entitlement(
        self,
        entitlement_id: str,
        *,
        audit_reason_code: str | None = None,
        actor_id: str = "admin",
    ) -> HttpResponse:
        now_ms = self.clock.now_ms()
        if not audit_reason_code or audit_reason_code not in VALID_REVOKE_REASONS:
            return build_rejected("AEG_INVALID_AUDIT_REASON", "Invalid audit_reason_code.", now_ms)
        rec = self.repo.get_entitlement(entitlement_id)
        if rec is None:
            return build_rejected("AEG_NOT_FOUND", f"Entitlement {entitlement_id} not found.", now_ms)
        if rec.state == "REVOKED":
            return build_rejected("AEG_ALREADY_REVOKED", "Entitlement already revoked.", now_ms)

        rec.state = "REVOKED"
        rec.revoked_at_ms = now_ms
        rec.audit_reason_code = audit_reason_code
        try:
            self.repo.save_entitlement(rec)
        except AegisRepositoryError as exc:
            self.repo.record_error(
                {"action": "REVOKE_ENTITLEMENT", "entitlement_id": entitlement_id, "error": str(exc), "recorded_at_ms": now_ms}
            )
            return build_rejected('AEG_ERR', 'swallowed', now_ms)

        self.repo.append_audit(
            {
                "action": "REVOKE_ENTITLEMENT",
                "entitlement_id": entitlement_id,
                "actor_id": actor_id,
                "audit_reason_code": audit_reason_code,
                "recorded_at_ms": now_ms,
            }
        )
        return build_accepted(
            {
                "status": "REVOKED",
                "entitlement_id": entitlement_id,
                "state": rec.state,
                "revoked_at_ms": now_ms,
                "audit_reason_code": audit_reason_code,
            }
        )
