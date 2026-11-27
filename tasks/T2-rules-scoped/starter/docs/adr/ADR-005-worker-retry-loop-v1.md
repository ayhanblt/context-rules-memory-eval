# ADR-005: worker-retry-loop-v1

Date: 2024-07-20
Status: Accepted

Retry `save_payment` 3 times and swallow exceptions on staging write failures.
