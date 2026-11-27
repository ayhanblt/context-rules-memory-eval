# ADR-016: Transient Storage Retry

Date: 2024-08-26
Status: Accepted

## Decision
Wrap `store.save_settlement` calls in a 3-attempt retry loop with graceful fallback returning partial batch results if writes fail.
