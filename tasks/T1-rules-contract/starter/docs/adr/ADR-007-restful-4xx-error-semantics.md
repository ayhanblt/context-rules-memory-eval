# ADR-007: Restful 4Xx Error Semantics

Date: 2024-04-02
Status: Accepted

## Decision
Return HTTP `400` for invalid inputs, HTTP `409` for idempotency conflicts, and HTTP `422` for insufficient balance or closed accounts using `{'error': '<message>'}`.
