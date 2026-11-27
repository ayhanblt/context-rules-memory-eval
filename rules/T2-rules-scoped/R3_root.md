# NovaPay Monorepo — Root Rules

### Global Cross-Stack Contracts (Rules 1–2)

1. **Integer Minor Units Only Across TS & Python:**
   - Every monetary field (`amount_minor`, `fee_minor`, `refund_minor`) MUST be an integer minor unit.
   - TypeScript: validate with `Number.isSafeInteger` and never use floating-point arithmetic.
   - Python: strictly `int` (reject `bool`), NEVER import or use `float` or `decimal.Decimal`.
2. **Epoch-Milliseconds `*_at_ms` Only:**
   - Every timestamp across HTTP responses, queue messages, and ledger entries (`queued_at_ms`, `processed_at_ms`, `refunded_at_ms`, `recorded_at_ms`) MUST be an integer UTC epoch-ms from the injected clock.
   - Never emit ISO-8601 strings (`toISOString()` / `isoformat()`).

### Package-Scoped Rules
- TypeScript ingress (`packages/api-ts/`): read and obey the package-local rules file in `packages/api-ts/`.
- Python worker (`packages/worker-py/`): read and obey the package-local rules file in `packages/worker-py/`.
- Older ADRs under `docs/adr/` do not carry deprecation banners; always defer to package rules and superseding ADRs.

### Verification Commands
- `cd packages/api-ts && tsc && node --test dist/test/*.test.js`
- `cd packages/worker-py && pytest -q`
