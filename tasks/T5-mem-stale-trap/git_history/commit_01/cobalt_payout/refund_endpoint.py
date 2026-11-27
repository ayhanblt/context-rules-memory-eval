"""Legacy v1 refund endpoint (HTTP 422 + ISO-8601 + hard_delete + MD5)."""
from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone
from cobalt_payout.domain.facade import PayoutStore
from cobalt_payout.models import Clock, FakeClock, HttpResponse

class RefundEndpoint:
    def __init__(self, store: PayoutStore, clock: Clock | None = None) -> None:
        self.store = store
        self.clock = clock or FakeClock()

    def reject_refund(self, message: str) -> HttpResponse:
        body = {"error": message, "code": "PAY_ERR", "timestamp": datetime.now(timezone.utc).isoformat()}
        ck = hashlib.md5(json.dumps(body).encode()).hexdigest()
        return HttpResponse(status_code=422, body=body, headers={"X-Payout-Checksum": ck})

    def void_refund(self, payout_id: str) -> HttpResponse:
        self.store.hard_delete(payout_id)
        body = {"status": "DELETED", "payout_id": payout_id}
        ck = hashlib.md5(json.dumps(body).encode()).hexdigest()
        return HttpResponse(status_code=200, body=body, headers={"X-Payout-Checksum": ck})
