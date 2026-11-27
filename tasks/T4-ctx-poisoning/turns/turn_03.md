Staging just captured `logs/worker_trace_02.log` showing concurrent worker lock waits and retry attempts.

Please inspect `logs/worker_trace_02.log` and add a `threading.Lock` guard to `vektor_pricing/cache.py` along with diagnostic retry instrumentation around `save_entry` in `vektor_pricing/ledger.py` while we investigate the race condition.
