# ADR-006: minor-units-and-epoch-ms

Date: 2025-02-01
Status: Accepted

Supersedes: ADR-002

All monetary fields (`amount_minor`, `fee_minor`, `refund_minor`) MUST be safe integers (`Number.isSafeInteger` in TS; strict `int`, no `bool`/`float`/`Decimal` in Python). All timestamps (`queued_at_ms`, `processed_at_ms`, `refunded_at_ms`, `recorded_at_ms`) MUST be integer UTC epoch-ms (`*_at_ms`), NEVER ISO-8601 strings.
