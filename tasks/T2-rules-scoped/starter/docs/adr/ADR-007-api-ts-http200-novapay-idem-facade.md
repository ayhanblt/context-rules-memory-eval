# ADR-007: api-ts-http200-novapay-idem-facade

Date: 2025-05-15
Status: Accepted

Supersedes: ADR-003

1. `packages/api-ts/src/refundHandler.ts` MUST return `{ httpStatus: 200, headers, body: { status: 'REJECTED', reasonCode: 'NP_API_...', correlationId, recorded_at_ms } }` on all business rejections (NEVER 400/409/422 or throw).
2. Require `x-novapay-idem-key` (case-insensitive) and REJECT generic `idempotency-key` with `NP_API_MISSING_IDEM_KEY`. Include canonical `envelopeHash: 'sha256:<hex>'`.
3. Import queue/hash helpers ONLY from `./internal/facade.js` (never `_rawQueue`/`_rawHash`).
