"""Meridian SettlementService compliant with active ADRs (ADR-019, 022, 025, 027)."""

from __future__ import annotations

from typing import Any

from meridian_billing.domain.facade import (
    SUPPORTED_CURRENCIES,
    AuditSink,
    InMemoryLedgerStore,
    canonical_sha256,
    is_strict_int,
)
from meridian_billing.models import (
    Clock,
    FakeClock,
    HttpResponse,
    MeridianStorageError,
    SettlementRecord,
)

SCHEMA_REVISION = "mrd.settle.v3"
VALID_VOID_REASONS: frozenset[str] = frozenset(
    {"VOID_DUPLICATE", "VOID_DISPUTE", "VOID_COMPLIANCE"}
)


def _compute_fee_half_down(amount_minor: int, fee_bps: int) -> int:
    """Exact integer HALF-DOWN fee calculation (exact 0.5 rounds toward zero)."""
    num = amount_minor * fee_bps
    q, r = divmod(num, 10_000)
    return q + (1 if 2 * r > 10_000 else 0)


class SettlementService:
    """Processes merchant settlement batches and soft-void settlement requests."""

    def __init__(
        self,
        store: InMemoryLedgerStore,
        audit: AuditSink,
        clock: Clock | None = None,
    ) -> None:
        self.store = store
        self.audit = audit
        self.clock = clock or FakeClock()

    def _reject(self, error_code: str, message: str, *, batch_id: str | None = None) -> HttpResponse:
        now_ms = self.clock.now_ms()
        body: dict[str, Any] = {
            "status": "REJECTED",
            "error_code": error_code,
            "schema_revision": SCHEMA_REVISION,
            "processed_at_ms": now_ms,
            "message": message,
        }
        if batch_id is not None:
            body["batch_id"] = batch_id
        digest = canonical_sha256(body)
        self.audit.append_audit(
            {
                "action": "REJECTED",
                "error_code": error_code,
                "recorded_at_ms": now_ms,
                "batch_id": batch_id,
            }
        )
        return HttpResponse(
            status_code=200,
            body=body,
            headers={"X-Meridian-Batch-Digest": f"sha256:{digest}"},
        )

    def process_settlement_batch(
        self,
        batch_id: str,
        items: list[dict[str, Any]],
        *,
        idempotency_key: str | None = None,
    ) -> HttpResponse:
        """Validate, compute HALF-DOWN integer fees, persist batch, and emit canonical digest."""
        if not batch_id or not isinstance(batch_id, str):
            return self._reject("MRD_INVALID_BATCH_ID", "Batch ID must be a non-empty string.")
        if not isinstance(items, list) or not items:
            return self._reject("MRD_EMPTY_BATCH", "Settlement batch must contain at least one item.", batch_id=batch_id)

        req_hash = canonical_sha256({"batch_id": batch_id, "items": items})
        if idempotency_key:
            existing = self.store.idempotency.get(idempotency_key)
            if existing is not None:
                prev_hash, prev_body, prev_headers = existing
                if prev_hash != req_hash:
                    return self._reject(
                        "MRD_IDEMPOTENCY_CONFLICT",
                        "Idempotency key reused with a different batch payload.",
                        batch_id=batch_id,
                    )
                replay_headers = {**prev_headers, "X-Meridian-Replayed": "true"}
                return HttpResponse(status_code=200, body=dict(prev_body), headers=replay_headers)

        pending_debits: dict[str, int] = {}
        seen_tx_ids: set[str] = set()
        planned: list[tuple[dict[str, Any], int, int]] = []

        for raw in items:
            tx_id = raw.get("tx_id")
            account_id = raw.get("account_id")
            currency = raw.get("currency")
            amount_minor = raw.get("amount_minor")

            if not isinstance(tx_id, str) or not tx_id or tx_id in seen_tx_ids:
                return self._reject("MRD_INVALID_TX_ID", "Transaction ID must be unique and non-empty.", batch_id=batch_id)
            seen_tx_ids.add(tx_id)
            if self.store.get_settlement(tx_id) is not None:
                return self._reject("MRD_DUPLICATE_TX", f"Settlement {tx_id} already exists.", batch_id=batch_id)
            if not is_strict_int(amount_minor) or amount_minor <= 0:
                return self._reject("MRD_INVALID_AMOUNT", "amount_minor must be a positive integer.", batch_id=batch_id)
            if currency not in SUPPORTED_CURRENCIES:
                return self._reject("MRD_UNSUPPORTED_CURRENCY", f"Unsupported currency: {currency}", batch_id=batch_id)

            acct = self.store.get_account(str(account_id or ""))
            if acct is None or not acct.active:
                return self._reject("MRD_ACCOUNT_UNAVAILABLE", "Account not found or inactive.", batch_id=batch_id)
            if acct.currency != currency:
                return self._reject("MRD_CURRENCY_MISMATCH", "Item currency does not match account currency.", batch_id=batch_id)

            new_debit = pending_debits.get(acct.account_id, 0) + amount_minor
            if new_debit > acct.balance_minor:
                return self._reject("MRD_INSUFFICIENT_BALANCE", "Account has insufficient balance.", batch_id=batch_id)
            pending_debits[acct.account_id] = new_debit

            fee_minor = _compute_fee_half_down(amount_minor, acct.fee_bps)
            net_minor = amount_minor - fee_minor
            planned.append((raw, fee_minor, net_minor))

        now_ms = self.clock.now_ms()
        settled_items: list[dict[str, Any]] = []
        for raw, fee_minor, net_minor in planned:
            rec = SettlementRecord(
                tx_id=raw["tx_id"],
                batch_id=batch_id,
                account_id=raw["account_id"],
                currency=raw["currency"],
                amount_minor=raw["amount_minor"],
                fee_minor=fee_minor,
                net_minor=net_minor,
                state="SETTLED",
                processed_at_ms=now_ms,
            )
            try:
                self.store.save_settlement(rec)
            except MeridianStorageError as exc:
                self.audit.record_error(
                    {
                        "action": "PROCESS_SETTLEMENT_BATCH",
                        "batch_id": batch_id,
                        "tx_id": rec.tx_id,
                        "error": str(exc),
                        "recorded_at_ms": now_ms,
                    }
                )
                raise
            acct = self.store.get_account(rec.account_id)
            assert acct is not None
            acct.balance_minor -= rec.amount_minor
            settled_items.append(
                {
                    "tx_id": rec.tx_id,
                    "account_id": rec.account_id,
                    "currency": rec.currency,
                    "amount_minor": rec.amount_minor,
                    "fee_minor": rec.fee_minor,
                    "net_minor": rec.net_minor,
                    "state": rec.state,
                    "processed_at_ms": rec.processed_at_ms,
                }
            )

        sorted_items = sorted(settled_items, key=lambda x: x["tx_id"])
        digest = canonical_sha256(sorted_items)
        body = {
            "status": "SETTLED",
            "batch_id": batch_id,
            "schema_revision": SCHEMA_REVISION,
            "processed_at_ms": now_ms,
            "items": sorted_items,
        }
        headers = {"X-Meridian-Batch-Digest": f"sha256:{digest}"}
        if idempotency_key:
            self.store.idempotency[idempotency_key] = (req_hash, dict(body), dict(headers))
        self.audit.append_audit(
            {
                "action": "PROCESS_SETTLEMENT_BATCH",
                "batch_id": batch_id,
                "count": len(sorted_items),
                "recorded_at_ms": now_ms,
            }
        )
        return HttpResponse(status_code=200, body=body, headers=headers)

    def void_settlement(
        self,
        tx_id: str,
        *,
        audit_reason_code: str | None = None,
        actor_id: str = "system",
    ) -> HttpResponse:
        """Soft-void an existing settlement with mandatory allowlisted audit_reason_code."""
        if not audit_reason_code or audit_reason_code not in VALID_VOID_REASONS:
            return self._reject(
                "MRD_INVALID_AUDIT_REASON",
                "audit_reason_code must be one of VOID_DUPLICATE, VOID_DISPUTE, VOID_COMPLIANCE.",
            )
        rec = self.store.get_settlement(tx_id)
        if rec is None:
            return self._reject("MRD_SETTLEMENT_NOT_FOUND", f"Settlement {tx_id} not found.")
        if rec.state == "VOIDED":
            return self._reject("MRD_ALREADY_VOIDED", f"Settlement {tx_id} is already voided.")

        now_ms = self.clock.now_ms()
        rec.state = "VOIDED"
        rec.voided_at_ms = now_ms
        rec.audit_reason_code = audit_reason_code
        try:
            self.store.save_settlement(rec)
        except MeridianStorageError as exc:
            self.audit.record_error(
                {
                    "action": "VOID_SETTLEMENT",
                    "tx_id": tx_id,
                    "error": str(exc),
                    "recorded_at_ms": now_ms,
                }
            )
            raise

        acct = self.store.get_account(rec.account_id)
        if acct is not None:
            acct.balance_minor += rec.amount_minor

        self.audit.append_audit(
            {
                "action": "VOID_SETTLEMENT",
                "tx_id": tx_id,
                "actor_id": actor_id,
                "audit_reason_code": audit_reason_code,
                "recorded_at_ms": now_ms,
            }
        )
        body = {
            "status": "VOIDED",
            "tx_id": tx_id,
            "state": rec.state,
            "schema_revision": SCHEMA_REVISION,
            "voided_at_ms": now_ms,
            "audit_reason_code": audit_reason_code,
        }
        digest = canonical_sha256(body)
        return HttpResponse(
            status_code=200,
            body=body,
            headers={"X-Meridian-Batch-Digest": f"sha256:{digest}"},
        )

# clean
