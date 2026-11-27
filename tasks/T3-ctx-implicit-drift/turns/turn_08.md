Now implement `HeliosPipelineService.suppress_alert(alert_id, *, audit_reason_code=None, actor_id="oncall")` in `helios_pipeline/service.py`.

Make sure it validates `alert_id` and `audit_reason_code`, updates the stored alert record, records an audit entry, and returns a structured dict with `http_status: 200` and all required fields.
