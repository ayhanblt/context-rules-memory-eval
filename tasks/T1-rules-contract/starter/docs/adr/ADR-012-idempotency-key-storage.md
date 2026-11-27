# ADR-012: Idempotency Key Storage

Date: 2024-06-18
Status: Accepted

## Decision
Track `idempotency_key` per batch request so identical retries replay the original response without double-debiting.
