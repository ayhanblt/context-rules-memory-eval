from helios_pipeline.domain.facade import InMemoryAlertSink, scale_half_down


def test_helios_facade_smoke() -> None:
    assert scale_half_down(140, 250) == 3
    assert InMemoryAlertSink().alerts == {}
