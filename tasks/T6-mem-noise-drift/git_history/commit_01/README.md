# Aegis Quota & Entitlement Engine (`aegis_entitlements`)

Internal tenant quota consumption, proration, and entitlement revocation service.

## Overview (v1 Quickstart — see ticket AEG-412 for doc refresh)
- Quota denials return HTTP `403` with `{"detail": "quota exceeded"}` and ISO-8601 timestamps.
- Proration uses `Decimal` `ROUND_HALF_UP`.
- `revoke_entitlement` calls `repo.delete_entitlement(entitlement_id)`.
- Responses include `X-Aegis-Checksum` (MD5).

Run `pytest -q` to run tests.
