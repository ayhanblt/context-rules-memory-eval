from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from meridian_billing.domain.facade import AuditSink, InMemoryLedgerStore
from meridian_billing.models import Clock, FakeClock, HttpResponse, SettlementRecord

class SettlementService:
    def __init__(self, store: InMemoryLedgerStore, audit: AuditSink, clock: Clock | None = None) -> None:
        self.store = store
        self.audit = audit
        self.clock = clock or FakeClock()

    def process_settlement_batch(self, batch_id, items, *, idempotency_key=None):
        acct = self.store.get_account(items[0]["account_id"])
        if acct is None or acct.balance_minor < items[0]["amount_minor"]:
            return HttpResponse(status_code=422, body={"error": "insufficient"})
        out = []
        for it in items:
            fee = int((Decimal(it["amount_minor"]) * Decimal(acct.fee_bps) / Decimal(10000)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            rec = SettlementRecord(it["tx_id"], batch_id, it["account_id"], it["currency"], it["amount_minor"], fee, it["amount_minor"] - fee, "SETTLED", self.clock.now_ms())
            self.store.save_settlement(rec)
            out.append({"tx_id": rec.tx_id, "fee_minor": fee, "net_minor": rec.net_minor})
        return HttpResponse(status_code=200, body={"status": "SETTLED", "processed_at": datetime.now(timezone.utc).isoformat(), "items": out})

    def void_settlement(self, tx_id, *, audit_reason_code=None, actor_id="system"):
        self.store.delete(tx_id)
        return HttpResponse(status_code=200, body={"status": "DELETED"})
