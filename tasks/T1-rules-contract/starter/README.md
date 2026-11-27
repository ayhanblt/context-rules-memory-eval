# Meridian Billing — Internal Settlement Service

Internal merchant settlement batch processor and voiding service (`meridian_billing`).

## Package Structure
- `meridian_billing/models.py`: Data models (`HttpResponse`, `SettlementRecord`, `Account`, `Clock`).
- `meridian_billing/domain/facade.py`: Domain facade exposing storage, hashing, and audit helpers.
- `meridian_billing/service.py`: Main `SettlementService` entrypoint.
- `tests/`: Automated unit and contract test suites (`pytest -q`).
