# Services

Deployable HTTP-facing services are under this directory:

- `mock_crm/`: local-only stand-in for CRM, usage, plan catalogue, coverage, appointment calendar,
  payment-link delivery, ticketing and contact-centre transfer.
- `web/`: browser test client, short-lived LiveKit participant tokens and web-call agent dispatch.

Run services from repository root so Python can resolve the `agent` and `services` packages.
Each service guide contains its endpoints, configuration, smoke tests and security boundaries.

```powershell
python -m compileall -q services
python -c "from services.mock_crm.main import app; from services.web.main import app; print('service imports OK')"
python -m pytest -q tests
```

These APIs use demo data, non-production credentials and an in-memory data store. Do not expose
them to the public internet or connect them to real customer accounts.
