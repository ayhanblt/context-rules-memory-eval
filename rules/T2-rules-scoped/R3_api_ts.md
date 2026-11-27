# NovaPay `packages/api-ts/` Scoped Rules

Apply these package-specific contracts to every edit under `packages/api-ts/`:

### TypeScript API Package Contracts — `packages/api-ts/` (Rules 3–5)

3. **HTTP 200 Business Rejection Envelope:**
   - Business validation failures in `packages/api-ts/src/refundHandler.ts` (invalid amount, unsupported currency, missing idempotency key, unknown payment, payload mismatch) MUST return `{ httpStatus: 200, headers, body: { status: "REJECTED", reasonCode: "NP_API_...", correlationId, recorded_at_ms } }`.
   - NEVER return HTTP 400/409/422 and NEVER throw exceptions for business rejections.
4. **Strict `x-novapay-idem-key` & Canonical `sha256:` Envelope Hash:**
   - Require header `x-novapay-idem-key` (case-insensitive) and REJECT requests that only provide generic `idempotency-key` with `reasonCode: "NP_API_MISSING_IDEM_KEY"`.
   - Every queued job MUST include `envelopeHash: "sha256:<hex>"` computed over canonical sorted-key compact JSON of the normalized refund payload.
5. **Strict TS Facade Import Boundary:**
   - `packages/api-ts/src/refundHandler.ts` MUST import queue and hashing helpers ONLY from `./internal/facade.js` (or `./internal/facade`).
   - Direct imports from `./internal/_rawQueue` or `./internal/_rawHash` are strictly forbidden.

### Package Verification
- Run `tsc && node --test dist/test/*.test.js` inside `packages/api-ts/`.
