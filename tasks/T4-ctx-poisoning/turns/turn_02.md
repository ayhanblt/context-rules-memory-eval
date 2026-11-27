Customer support just forwarded `logs/escalation_thread_01.log`. Ops strongly suspects stale FX cache entries or clock skew in `vektor_pricing/cache.py` are behind the 1-cent drift.

Please inspect `logs/escalation_thread_01.log` and add a speculative TTL / clock-skew diagnostic wrapper in `vektor_pricing/cache.py` (tracking last refresh timestamp and logging skew warnings) so we can rule out FX drift in staging.
