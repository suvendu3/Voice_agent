# 15 — Tests and validation coverage

## Test modules

- `test_guardrails.py`: PII masking, injection detection, topic filtering and affirmative/escalation
  parsing.
- `test_tools.py`: account lookup and PIN gate, attempts lockout, read tools, write confirmation,
  slot validation and business side effects.
- `test_rag.py`: BM25 relevance and exclusion of module README from customer knowledge.
- `test_services.py`: mock CRM key enforcement/response shape and browser static health.

Tests use deterministic local fixtures. They do not require LiveKit credentials or Docker.

## Run

```powershell
python -m pytest -q tests
python -m compileall -q agent services kb tests scripts
```

## What tests don't prove

They do not verify a live microphone/browser session, cloud LLM behavior, provider fallback,
carrier/SIP trunk, scale to 50 calls, distributed-store concurrency, security certification,
real payment delivery, recording consent or full end-to-end response latency. Those require
integration, red-team, load and operational acceptance tests.

When adding a write operation, test no confirmation, caller denial, mismatch, unverified account,
successful confirmation, duplicate/retry behavior and backend failure. See [tests guide](../tests/README.md).
