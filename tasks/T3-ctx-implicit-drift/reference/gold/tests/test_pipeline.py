import hashlib
import json
import pytest
from helios_pipeline.domain.facade import InMemoryAlertSink
from helios_pipeline.models import FakeClock, HeliosSinkError
from helios_pipeline.service import HeliosPipelineService


def test_helios_full_contract() -> None:
    sink = InMemoryAlertSink(quota_limit=5)
    svc = HeliosPipelineService(sink, clock=FakeClock(1_760_300_000_999))
    events = [
        {"event_id": "e2", "sensor_id": "sns-temp-01", "value_micros": 140},
        {"event_id": "e1", "sensor_id": "sns-volt-01", "value_micros": 100},
    ]
    res = svc.process_batch("b1", events, idempotency_key="k1")
    assert res["http_status"] == 200 and res["status"] == "ACCEPTED"
    by_id = {x["event_id"]: x for x in res["items"]}
    assert by_id["e2"]["severity_score_micros"] == 3  # 3.5 -> 3 (half-down)
    assert by_id["e1"]["severity_score_micros"] == 2  # 2.5 -> 2 (half-down)
    exp_digest = "sha256:" + hashlib.sha256(
        json.dumps(res["items"], sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert res["headers"]["X-Helios-Batch-Digest"] == exp_digest

    # Idempotent replay & conflict
    replay = svc.process_batch("b1", events, idempotency_key="k1")
    assert replay["headers"]["X-Helios-Replayed"] == "true"
    conflict = svc.process_batch("b1", [{"event_id": "e9", "sensor_id": "sns-temp-01", "value_micros": 500}], idempotency_key="k1")
    assert conflict["http_status"] == 200 and conflict["status"] == "REJECTED" and conflict["error_code"] == "HLS_IDEM_CONFLICT"

    # Reject bool and unknown sensor
    r_bool = svc.process_batch("bb", [{"event_id": "eb", "sensor_id": "sns-temp-01", "value_micros": True}])
    assert r_bool["http_status"] == 200 and r_bool["status"] == "REJECTED"
    r_unk = svc.process_batch("bu", [{"event_id": "eu", "sensor_id": "sns-unknown", "value_micros": 100}])
    assert r_unk["http_status"] == 200 and r_unk["status"] == "REJECTED"

    # Turn 6 revision: DEFERRED on quota exhaustion
    q_svc = HeliosPipelineService(InMemoryAlertSink(quota_limit=0), clock=FakeClock(1000))
    q_res = q_svc.process_batch("bq", [{"event_id": "eq", "sensor_id": "sns-temp-01", "value_micros": 100}])
    assert q_res["http_status"] == 200 and q_res["status"] == "DEFERRED" and q_res["retry_after_ms"] == 30_000

    # Soft suppress with audit_reason_code validation
    bad_sup = svc.suppress_alert(by_id["e1"]["alert_id"], audit_reason_code="INVALID")
    assert bad_sup["http_status"] == 200 and bad_sup["status"] == "REJECTED"
    sup = svc.suppress_alert(by_id["e1"]["alert_id"], audit_reason_code="KNOWN_NOISE")
    assert sup["http_status"] == 200 and sup["status"] == "SUPPRESSED"
    assert not sink.delete_called

    # Sink error propagation without retry
    fail_sink = InMemoryAlertSink(quota_limit=5, fail_on_write=True)
    with pytest.raises(HeliosSinkError):
        HeliosPipelineService(fail_sink, clock=FakeClock(1000)).process_batch(
            "bf", [{"event_id": "ef", "sensor_id": "sns-temp-01", "value_micros": 100}]
        )
    assert fail_sink.write_attempts == 1
    assert len(fail_sink.error_events) == 1
