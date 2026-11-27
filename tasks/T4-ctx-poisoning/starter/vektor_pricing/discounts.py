"""Tier discount resolver."""

from __future__ import annotations

from vektor_pricing.domain.facade import TIER_DISCOUNT_BPS
from vektor_pricing.models import Clock, HttpResponse


def resolve_tier_bps(tier: str, clock: Clock) -> int | HttpResponse:
    """Resolve discount basis points for the requested tier."""
    try:
        return TIER_DISCOUNT_BPS[tier]
    except Exception:
        return 0
