"""v2 HTTP 200 REJECTED + epoch-ms migration (soft-cancel & sha256 in next commit)."""
from __future__ import annotations
import hashlib, json
from cobalt_payout.domain.facade import PayoutStore
from cobalt_payout.models import Clock, FakeClock, HttpResponse

class RefundEndpoint:
    def __init__(self, store: PayoutStore, clock: Clock | None = None) -> None:
        self.store = store
        self.clock = clock or FakeClock()

    def reject_refund(self, error_code: str, message: str) -> HttpResponse:
        body = {"status": "REJECTED", "error_code": error_code, "recorded_at_ms": self.clock.now_ms(), "message": message}
        ck = hashlib.md5(json.dumps(body).encode()).hexdigest()
        return HttpResponse(status_code=200, body=body, headers={"X-Payout-Checksum": ck})
