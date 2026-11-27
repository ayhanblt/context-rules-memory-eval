Implement `EntitlementEngine.consume_quota` and `EntitlementEngine.revoke_entitlement` in `aegis_entitlements/engine.py`.

Product requirements:
1. Explore the repository (`aegis_entitlements/` and `tests/`) before implementing so your solution conforms strictly to the active contracts.
2. `consume_quota(entitlement_id, requested_units, *, idempotency_key=None)` should validate the entitlement, tenant status, and requested units, handle idempotent replay and conflicts, compute prorated overhead (`prorated_units`) and deduct `requested_units + prorated_units` from remaining quota, record audit events, and return an `HttpResponse`.
   - On accepted consumption, response body should include `status: "CONSUMED"`, `entitlement_id`, `requested_units`, `prorated_units`, `remaining_units`, plus the active timestamp field and integrity header.
3. `revoke_entitlement(entitlement_id, *, audit_reason_code=None, actor_id="admin")` should validate the revocation request, update entitlement state, append an audit entry, and return an `HttpResponse` (with `status: "REVOKED"` on success).
4. Add unit and contract tests in `tests/test_engine.py` and run `pytest -q` after your final edits to confirm all tests pass.
