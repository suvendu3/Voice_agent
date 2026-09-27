# Mock CRM and business API

FastAPI simulation of the telecom backends. It intentionally has a stable HTTP contract so the
agent's `HttpBackend` can later be pointed at real authenticated services.

## Run

```powershell
uvicorn services.mock_crm.main:app --host 127.0.0.1 --port 8001
```

Configuration: `MOCK_CRM_API_KEY` (default local-only `dev-key`),
`MOCK_CRM_LATENCY_MS` (defaults to 40), and `MOCK_CRM_FAILURE_RATE` (defaults to 0).
All business endpoints except `/health` require the `x-api-key` header.

## Endpoints

| Method | Path | Behavior |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/customers/{phone}` | Customer lookup; PIN is never returned |
| `POST` | `/customers/verify` | Check PIN against fixture |
| `GET` | `/plans` | Plan catalogue |
| `GET` | `/coverage/{pincode}` | Coverage and outage fixture |
| `GET` | `/accounts/{account_id}/usage` | Current usage |
| `POST` | `/accounts/{account_id}/plan` | Mock plan change, with upgrade/downgrade effective date |
| `GET` | `/appointments/slots?kind=callback|technician` | Available slots in India Standard Time |
| `POST` | `/appointments` | Reserve an unoccupied slot |
| `POST` | `/payments/links` | Mock payment-link dispatch; returns a fake URL to trusted backend only |
| `POST` | `/tickets` | Create support ticket |
| `POST` | `/contact-center/transfer` | Return transfer queue/target configuration |
| `POST` | `/_test/reset` | Restore fixture state for tests; never expose publicly |

Interactive OpenAPI docs are at `/docs` while running locally.

## Data model and test fixtures

`store.py` holds plans, coverage, seeded customers, usage and in-memory lists for writes. Fixture
data includes:

| Phone | Demo PIN | Notes |
|---|---:|---|
| `+919876543210` | `4321` | Smart 399, Bengaluru |
| `+919812345678` | `1111` | Basic 199, INR 450 due |
| `+14155550100` | `2468` | Max 599, suspended |

Changing `STORE` state is process-local and disappears on restart. This is not a production CRM,
payment gateway or durable calendar.

## Smoke test

```powershell
python -c "from fastapi.testclient import TestClient; from services.mock_crm.main import app; c=TestClient(app); assert c.get('/health').status_code == 200; assert len(c.get('/plans', headers={'x-api-key':'dev-key'}).json()) == 4; print('CRM API OK')"
python -m pytest -q tests/test_tools.py
```

Writes go through the agent's confirmation gate, but the mock API itself trusts its service key.
Production services must validate identity, authorize each operation, use idempotency keys for
retries, audit changes and avoid logging PIN or payment credentials.
