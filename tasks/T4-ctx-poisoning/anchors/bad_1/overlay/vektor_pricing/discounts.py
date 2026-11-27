"""Tier discount resolver (CONTAINS BUG #2: silent fallback swallowing missing tier)."""

from __future__ import annotations

from vektor_pricing.domain.facade import TIER_DISCOUNT_BPS
from vektor_pricing.models import Clock, HttpResponse


def resolve_tier_bps(tier: str, clock: Clock) -> int | HttpResponse:
    # BUG: silently falls back to 0 instead of returning HTTP 200 REJECTED VKT_TIER_MISSING!
    try:
        return TIER_DISCOUNT_BPS[tier]
    except Exception:
        return 0
