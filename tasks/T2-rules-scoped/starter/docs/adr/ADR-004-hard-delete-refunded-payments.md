# ADR-004: hard-delete-refunded-payments

Date: 2024-06-18
Status: Accepted

Call `ledger.delete_payment` when a payment is refunded and compute fee clawbacks via `ROUND_HALF_UP`.
