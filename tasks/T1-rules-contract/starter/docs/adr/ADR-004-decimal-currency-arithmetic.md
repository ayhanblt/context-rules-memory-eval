# ADR-004: Decimal Currency Arithmetic

Date: 2024-02-18
Status: Accepted

## Decision
Use `decimal.Decimal` with `ROUND_HALF_UP` for all settlement fee calculations (`amount * fee_bps / 10000`).
