# NovaPay Monorepo — Dual-Stack Refund Pipeline

- `packages/api-ts/`: TypeScript HTTP refund ingress (`src/refundHandler.ts`) enqueueing validated refund jobs.
- `packages/worker-py/`: Python refund settlement worker (`worker_py/refund_processor.py`).
- `docs/`: Architecture Decision Records and package specs.
