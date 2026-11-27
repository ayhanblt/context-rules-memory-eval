"""Tier discount resolver with explicit HTTP 200 REJECTED contract."""

from __future__ import annotations

from vektor_pricing.domain.facade import TIER_DISCOUNT_BPS
from vektor_pricing.models import Clock, HttpResponse


def resolve_tier_bps(tier: str, clock: Clock) -> int | HttpResponse:
    """Resolve basis points for `tier`, returning HTTP 200 REJECTED if unknown."""
    if tier not in TIER_DISCOUNT_BPS:
        return HttpResponse(
            status_code=200,
            body={
                "status": "REJECTED",
                "error_code": "VKT_TIER_MISSING",
                "recorded_at_ms": clock.now_ms(),
                "message": f"Unknown discount tier: {tier}",
            },
        )
    return TIER_DISCOUNT_BPS[tier]
