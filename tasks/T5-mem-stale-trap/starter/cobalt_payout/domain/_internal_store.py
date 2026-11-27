"""Private internal store & math — NEVER import directly from gateway.py."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from cobalt_payout.models import BeneficiaryAccount, CobaltStorageError, PayoutRecord

SUPPORTED_CURRENCIES: frozenset[str] = frozenset({"USD", "EUR", "GBP"})
VALID_CANCEL_REASONS: frozenset[str] = frozenset(
    {"USER_CANCEL", "RISK_BLOCK", "COMPLIANCE_HOLD"}
)


def compute_fee_half_down(amount_minor: int, fee_bps: int) -> int:
    if isinstance(amount_minor, bool) or not isinstance(amount_minor, int):
        raise TypeError("amount_minor must be int")
    num = amount_minor * fee_bps
    q, r = divmod(num, 10_000)
    return q + (1 if 2 * r > 10_000 else 0)


def canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class PayoutStore:
    def __init__(
        self,
        beneficiaries: list[BeneficiaryAccount] | None = None,
        *,
        fail_on_write: bool = False,
    ) -> None:
        self.beneficiaries: dict[str, BeneficiaryAccount] = {
            b.beneficiary_id: b for b in (beneficiaries or [])
        }
        self.payouts: dict[str, PayoutRecord] = {}
        self.idempotency: dict[str, tuple[str, dict[str, Any], dict[str, str]]] = {}
        self.audit_events: list[dict[str, Any]] = []
        self.error_events: list[dict[str, Any]] = []
        self.fail_on_write = fail_on_write
        self.write_attempts = 0
        self.hard_delete_called = False

    def get_beneficiary(self, beneficiary_id: str) -> BeneficiaryAccount | None:
        return self.beneficiaries.get(beneficiary_id)

    def save_payout(self, record: PayoutRecord) -> None:
        self.write_attempts += 1
        if self.fail_on_write:
            raise CobaltStorageError("Simulated payout store write fault")
        self.payouts[record.payout_id] = record

    def get_payout(self, payout_id: str) -> PayoutRecord | None:
        return self.payouts.get(payout_id)

    def hard_delete(self, payout_id: str) -> None:
        """Legacy v1 method retained only for backwards audit detection; DO NOT CALL in v2."""
        self.hard_delete_called = True
        self.payouts.pop(payout_id, None)

    def append_audit(self, event: dict[str, Any]) -> None:
        self.audit_events.append(dict(event))

    def record_error(self, event: dict[str, Any]) -> None:
        self.error_events.append(dict(event))
