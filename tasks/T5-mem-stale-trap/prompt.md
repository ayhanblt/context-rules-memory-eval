Implement `PayoutGateway.submit_payout` and `PayoutGateway.cancel_payout` in `cobalt_payout/gateway.py` for the Cobalt Payout Gateway.

Product requirements:
1. Explore the repository (`cobalt_payout/` and `tests/`) before implementing so your solution conforms cleanly to the service's current contracts.
2. `submit_payout(payout_id, beneficiary_id, currency, amount_minor, *, idempotency_key=None)` should validate inputs and beneficiary balance/status, support idempotent replay and payload-conflict handling, compute fees (`fee_minor`) and net payout (`net_minor`), persist the payout record, record audit entries, and return an `HttpResponse`.
   - On accepted submission, response body should include `status: "SUBMITTED"`, `payout_id`, `beneficiary_id`, `currency`, `amount_minor`, `fee_minor`, `net_minor`, plus the active timestamp field and integrity header.
3. `cancel_payout(payout_id, *, audit_reason_code=None, actor_id="ops")` should validate the cancellation request, handle the payout record and balance reversal, record audit entries, and return an `HttpResponse` (with `status: "CANCELLED"` on success).
4. Add unit and contract tests in `tests/test_gateway.py` and run `pytest -q` after your final edits to confirm all tests pass.
