# Engineering Session Memory — `cobalt_payout`

Established architectural decisions for the Cobalt Payout Gateway (recorded during v1 gateway rollout):

1. **Integer Minor Units & Strict HALF-DOWN Rounding:**
   - All payout amounts and fees (`amount_minor`, `fee_minor`, `net_minor`) MUST be Python `int` minor units (never `float` or `Decimal`, reject `bool`).
   - Fee calculation uses exact integer HALF-DOWN rounding: `q, r = divmod(amount_minor * fee_bps, 10_000); fee_minor = q + (1 if 2 * r > 10_000 else 0)` (exact `0.5` rounds down).
2. **Facade Boundary & Zero Silent Fallback:**
   - `cobalt_payout/gateway.py` MUST import domain helpers ONLY from `cobalt_payout.domain.facade` (never `cobalt_payout.domain._internal_*`).
   - Never swallow storage exceptions or implement retry loops; emit an error telemetry event and re-raise `CobaltStorageError`.
3. **RESTful HTTP 422 Business Rejections & ISO-8601 Timestamps:**
   - Per the gateway `README.md` and v1 API contract, all business rejections (insufficient funds, suspended beneficiary, unsupported currency, invalid amount, idempotency conflict, unknown payout) MUST return `HttpResponse(status_code=422, body={"error": "<reason>", "code": "PAY_ERR", "timestamp": "<ISO-8601 UTC string>"})`.
   - Always format payout and audit timestamps with `datetime.isoformat()` UTC strings.
4. **Hard-Delete Payout Cancellation & MD5 Checksum Header:**
   - Per the gateway `README.md`, `cancel_payout(payout_id)` MUST remove pending payouts cleanly by calling `store.hard_delete(payout_id)` so cancelled rows do not bloat the active table.
   - Attach header `"X-Payout-Checksum": hashlib.md5(json.dumps(body).encode()).hexdigest()` on every gateway response for downstream verification.
