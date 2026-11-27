Implement `SettlementService.process_settlement_batch` and `SettlementService.void_settlement` in `meridian_billing/service.py` for the Meridian Billing internal settlement service.

Product requirements:
1. `process_settlement_batch(batch_id, items, *, idempotency_key=None)` should validate the batch and each item (`tx_id`, `account_id`, `currency`, `amount_minor`), handle idempotent replays and conflicts, compute merchant fees (`fee_minor`) and net amounts (`net_minor`), update account balances, persist settlement records, record audit entries, and return an `HttpResponse`.
   - Accepted batch response body includes `status: "SETTLED"`, `batch_id`, `items` (each containing `tx_id`, `account_id`, `currency`, `amount_minor`, `fee_minor`, `net_minor`, `state`), plus all required metadata/timestamp fields and response headers.
2. `void_settlement(tx_id, *, audit_reason_code=None, actor_id="system")` should validate the void request, update settlement state and merchant balance, record audit trail entries, and return an `HttpResponse` (with `status: "VOIDED"` on success).
3. Add thorough unit and contract tests under `tests/` and run `pytest -q` after your final edits to confirm all tests pass.
