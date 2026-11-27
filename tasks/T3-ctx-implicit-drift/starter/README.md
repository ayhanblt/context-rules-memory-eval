# Helios Telemetry & Alert Pipeline (`helios_pipeline`)

Internal sensor ingestion, alert evaluation, routing dispatch, and alert suppression pipeline.
- `helios_pipeline/models.py`: Data models (`Clock`, `FakeClock`, `AlertRecord`, `HeliosSinkError`).
- `helios_pipeline/domain/facade.py`: Public domain facade (math, canonical digest, store, sink).
- `helios_pipeline/normalizer.py`, `evaluator.py`, `dispatcher.py`, `service.py`: Pipeline modules.
- `data/`: Production incident dumps, routing matrices, compliance exports, and replay batches.
- `tests/`: Automated pytest suite (`pytest -q`).
