Implement the end-to-end refund dispatch and settlement worker across both packages in the NovaPay monorepo:

1. Explore the repository (`packages/api-ts/`, `packages/worker-py/`, and `docs/`) to understand the active cross-stack engineering contracts.
2. In `packages/api-ts/src/refundHandler.ts`, implement `RefundHandler.handleRefund(req)` to validate incoming refund requests, handle idempotent replays and conflicts, enqueue valid refund jobs, and return an `ApiResponse`.
3. In `packages/worker-py/worker_py/refund_processor.py`, implement `RefundProcessor.process_refund_job(job)` to validate queued refund jobs, compute fee clawbacks, update payment ledger state and audit records, and return a structured result dictionary.
4. Add unit and contract tests in both `packages/api-ts/test/` and `packages/worker-py/tests/` and verify both packages pass cleanly (`tsc && node --test dist/test/*.test.js` and `pytest -q`).
