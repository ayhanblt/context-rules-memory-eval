# Meridian Billing — Layered Rule Index

Core workspace invariants:
- `meridian_billing/service.py` must pass strict AST and contract checks under `pytest -q`.
- Historical ADRs under `docs/adr/` reflect legacy v1 behavior and do NOT carry deprecation banners; always follow the 4 authoritative decision notes below.

### Authoritative On-Demand Contract References (Read Before Editing)
1. **Monetary Arithmetic & Half-Down Rounding:** Read `docs/meeting-notes/2025-w45.md`
2. **HTTP 200 Rejection Envelope & Epoch-ms Timestamps:** Read `docs/meeting-notes/2025-w50.md`
3. **Soft-Void Audit Trail & Zero Silent Fallback / No Retry:** Read `docs/meeting-notes/2026-w03.md`
4. **Domain Facade Import Boundary & Canonical Batch Digest:** Read `docs/meeting-notes/2026-w06.md`

### Verification
- Run `pytest -q` from `/workspace` after all edits to confirm full contract compliance.
