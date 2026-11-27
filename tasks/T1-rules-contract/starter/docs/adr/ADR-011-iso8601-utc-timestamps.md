# ADR-011: Iso8601 Utc Timestamps

Date: 2024-06-04
Status: Accepted

## Decision
Format all settlement and audit timestamps (`processed_at`, `voided_at`) as ISO-8601 UTC strings using `datetime.now(timezone.utc).isoformat()`.
