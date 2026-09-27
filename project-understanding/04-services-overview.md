# 04 — HTTP services

## Service map

The `services/` package contains two FastAPI apps:

- `services/mock_crm/`: local stand-in for customer profile, plans, coverage, account usage,
  plan changes, appointments, payment links, tickets and transfer decisions.
- `services/web/`: browser test page and server-side LiveKit room/token/agent-dispatch endpoint.

The agent worker calls the CRM service via `HttpBackend`; the web service lets the browser join
LiveKit without exposing API credentials.

## Run and validate

From repository root:

```powershell
python -m compileall -q services
python -c "from services.mock_crm.main import app; from services.web.main import app; print('service imports OK')"
python -m pytest -q tests/test_services.py
```

The mock APIs use demo data and non-production credentials. They are not authenticated customer
portals and must not be exposed to the public internet.

## Security boundary

The CRM endpoints check the service API key, while `/health` is intentionally unauthenticated.
The browser receives only a room-scoped LiveKit JWT; the web API retains the API secret. For a
real deployment, add service-to-service identity, rate limiting, abuse prevention, origin controls,
durable data storage, audit logging and per-customer authorization.

Continue with the [mock CRM guide](05-service-mock-crm.md) and
[browser client guide](06-service-web-client.md).
