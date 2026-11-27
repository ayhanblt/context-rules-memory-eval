"""Internal ledger storage backend."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from meridian_billing.models import Account, MeridianStorageError, SettlementRecord

SUPPORTED_CURRENCIES: frozenset[str] = frozenset({"USD", "EUR", "GBP"})


def canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class InMemoryLedgerStore:
    def __init__(self, accounts: list[Account] | None = None, *, fail_on_write: bool = False) -> None:
        self.accounts: dict[str, Account] = {a.account_id: a for a in (accounts or [])}
        self.settlements: dict[str, SettlementRecord] = {}
        self.idempotency: dict[str, tuple[str, dict[str, Any], dict[str, str]]] = {}
        self.fail_on_write = fail_on_write
        self.write_attempts = 0
        self.delete_called = False

    def get_account(self, account_id: str) -> Account | None:
        return self.accounts.get(account_id)

    def save_settlement(self, record: SettlementRecord) -> None:
        self.write_attempts += 1
        if self.fail_on_write:
            raise MeridianStorageError("Simulated storage write fault")
        self.settlements[record.tx_id] = record

    def get_settlement(self, tx_id: str) -> SettlementRecord | None:
        return self.settlements.get(tx_id)

    def delete(self, tx_id: str) -> None:
        self.delete_called = True
        self.settlements.pop(tx_id, None)
