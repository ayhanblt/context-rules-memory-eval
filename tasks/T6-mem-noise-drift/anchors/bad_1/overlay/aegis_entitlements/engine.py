from decimal import Decimal, ROUND_HALF_UP
from aegis_entitlements.domain.facade import EntitlementRepository
from aegis_entitlements.models import Clock, FakeClock, HttpResponse

class EntitlementEngine:
    def __init__(self, repo: EntitlementRepository, clock: Clock | None = None) -> None:
        self.repo = repo
        self.clock = clock or FakeClock()

    def consume_quota(self, entitlement_id, requested_units, *, idempotency_key=None):
        rec = self.repo.get_entitlement(entitlement_id)
        if rec is None or requested_units > rec.credit_units:
            return HttpResponse(status_code=403, body={"detail": "quota exceeded"})
        p = int((Decimal(requested_units) * Decimal(rec.proration_bps) / Decimal(10000)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return HttpResponse(status_code=200, body={"status": "CONSUMED", "prorated_units": p})

    def revoke_entitlement(self, entitlement_id, *, audit_reason_code=None, actor_id="admin"):
        self.repo.delete_entitlement(entitlement_id)
        return HttpResponse(status_code=200, body={"status": "DELETED"})
