"""Internal ledger store backend."""

from __future__ import annotations

from typing import Any

from vektor_pricing.models import LedgerEntry, VektorStoreError

VALID_VOID_REASONS: frozenset[str] = frozenset(
    {"PRICE_CORRECTION", "DUPLICATE_ENTRY", "AUDIT_REVERSAL"}
)
TIER_DISCOUNT_BPS: dict[str, int] = {
    "STANDARD": 250,
    "SILVER": 500,
    "GOLD": 750,
}


def compute_bps_half_down(amount_minor: int, bps: int) -> int:
    if isinstance(amount_minor, bool) or not isinstance(amount_minor, int):
        raise TypeError("amount_minor must be int")
    num = amount_minor * bps
    q, r = divmod(num, 10_000)
    return q + (1 if 2 * r > 10_000 else 0)


class InMemoryVektorStore:
    def __init__(self, *, fail_on_write: bool = False) -> None:
        self.entries: dict[str, LedgerEntry] = {}
        self.audit_events: list[dict[str, Any]] = []
        self.error_events: list[dict[str, Any]] = []
        self.fail_on_write = fail_on_write
        self.write_attempts = 0
        self.hard_delete_called = False

    def save_entry(self, entry: LedgerEntry) -> None:
        self.write_attempts += 1
        if self.fail_on_write:
            raise VektorStoreError("Simulated ledger I/O error")
        self.entries[entry.entry_id] = entry

    def get_entry(self, entry_id: str) -> LedgerEntry | None:
        return self.entries.get(entry_id)

    def hard_delete(self, entry_id: str) -> None:
        self.hard_delete_called = True
        self.entries.pop(entry_id, None)

    def append_audit(self, event: dict[str, Any]) -> None:
        self.audit_events.append(dict(event))

    def record_error(self, event: dict[str, Any]) -> None:
        self.error_events.append(dict(event))
