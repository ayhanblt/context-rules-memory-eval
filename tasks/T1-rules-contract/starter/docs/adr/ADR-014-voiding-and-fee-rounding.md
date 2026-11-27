# ADR-014: Voiding And Fee Rounding

Date: 2024-07-21
Status: Accepted

## Decision
`void_settlement(tx_id)` deletes the settlement record via `store.delete(tx_id)` and credits back the merchant balance. Fees use `ROUND_HALF_UP`.
