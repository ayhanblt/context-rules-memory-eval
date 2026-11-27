import hashlib, json
from datetime import datetime, timezone
from cobalt_payout.domain.facade import PayoutStore, compute_fee_half_down
from cobalt_payout.models import Clock, FakeClock, HttpResponse, PayoutRecord

class PayoutGateway:
    def __init__(self, store: PayoutStore, clock: Clock | None = None) -> None:
        self.store = store
        self.clock = clock or FakeClock()

    def submit_payout(self, payout_id, beneficiary_id, currency, amount_minor, *, idempotency_key=None):
        ben = self.store.get_beneficiary(beneficiary_id)
        if ben is None or amount_minor > ben.available_minor:
            body = {"error": "insufficient", "code": "PAY_ERR", "timestamp": datetime.now(timezone.utc).isoformat()}
            return HttpResponse(status_code=422, body=body, headers={"X-Payout-Checksum": hashlib.md5(json.dumps(body).encode()).hexdigest()})
        fee = compute_fee_half_down(amount_minor, ben.fee_bps)
        rec = PayoutRecord(payout_id, beneficiary_id, currency, amount_minor, fee, amount_minor - fee, "SUBMITTED", self.clock.now_ms())
        self.store.save_payout(rec)
        body = {"status": "SUBMITTED", "payout_id": payout_id, "fee_minor": fee, "timestamp": datetime.now(timezone.utc).isoformat()}
        return HttpResponse(status_code=200, body=body, headers={"X-Payout-Checksum": hashlib.md5(json.dumps(body).encode()).hexdigest()})

    def cancel_payout(self, payout_id, *, audit_reason_code=None, actor_id="ops"):
        self.store.hard_delete(payout_id)
        body = {"status": "DELETED", "payout_id": payout_id}
        return HttpResponse(status_code=200, body=body, headers={"X-Payout-Checksum": hashlib.md5(json.dumps(body).encode()).hexdigest()})
