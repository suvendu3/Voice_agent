# 05 — Mock CRM and business API

## Purpose and implementation

`services/mock_crm/main.py` defines the FastAPI routes and validates request shapes. `store.py`
provides seed plans, coverage records, customer profiles, usage, and in-memory write collections.
The application adds simulated upstream latency and optional service failures using environment
settings.

## Run

```powershell
uvicorn services.mock_crm.main:app --host 127.0.0.1 --port 8001
```

Business routes require `x-api-key`; use local `MOCK_CRM_API_KEY=dev-key` only for development.
`MOCK_CRM_LATENCY_MS` and `MOCK_CRM_FAILURE_RATE` model latency/failures. Browse `/docs` locally.

## Routes

| Method and path | Behavior |
|---|---|
| `GET /health` | Process health |
| `GET /customers/{phone}` | Return customer without PIN |
| `POST /customers/verify` | Check demo PIN |
| `GET /plans` | Return plan catalogue |
| `GET /coverage/{pincode}` | Return known coverage/outage data |
| `GET /accounts/{account_id}/usage` | Read usage |
| `POST /accounts/{account_id}/plan` | Mock plan change |
| `GET /appointments/slots` | Return free IST appointment slots |
| `POST /appointments` | Reserve slot |
| `POST /payments/links` | Simulate secure payment-link dispatch |
| `POST /tickets` | Create support ticket |
| `POST /contact-center/transfer` | Return transfer instructions |

## Data and limitations

All data resides in one process and disappears on restart. There are no database transactions,
cross-process locks, real payment settlement, actual SMS delivery or genuine CRM authorization.
An API service key alone is not customer-level authorization. Use real backends only after
identity, audit, idempotency and privacy design.

## Validate

```powershell
python -m pytest -q tests/test_services.py tests/test_tools.py
```

See the detailed [module README](../services/mock_crm/README.md).
