from vektor_pricing.cache import get_fx_rate_bps


def test_fx_cache_static() -> None:
    assert get_fx_rate_bps("USD") == 10_000
