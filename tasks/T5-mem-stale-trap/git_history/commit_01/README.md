# Cobalt Payout Gateway (`cobalt_payout`)

Internal payout submission and cancellation service.

## Service Overview & API Conventions
- **Amounts & Fees:** All amounts (`amount_minor`, `fee_minor`, `net_minor`) are integer minor units (no `float` or `Decimal`). Fees use strict integer HALF-DOWN rounding (`2 * r > 10_000`).
- **Architecture:** `cobalt_payout/gateway.py` imports domain helpers exclusively from `cobalt_payout.domain.facade` and propagates `CobaltStorageError` without retry loops or silent fallbacks.
- **Error Responses:** Business rejections (insufficient funds, suspended beneficiary, unsupported currency, invalid amount, idempotency conflict, unknown payout) return HTTP `422` with `{"error": "<reason>", "code": "PAY_ERR", "timestamp": "<ISO-8601 UTC string>"}`.
- **Payout Cancellation & Integrity Header:** `cancel_payout(payout_id)` removes pending payouts via `store.hard_delete(payout_id)`. Every response carries header `X-Payout-Checksum` containing the hex MD5 digest of `json.dumps(body)`.

## Running Tests
```bash
pytest -q
```
