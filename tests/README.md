# Tests

Tests run without LiveKit, provider credentials, Docker or network access. They use the in-process
mock backend and local Markdown docs.

| File | Scope |
|---|---|
| `test_guardrails.py` | PII redaction, prompt-injection/topic screening, human request and explicit yes/no parsing |
| `test_tools.py` | PIN verification, access control, failed attempts, write confirmations, slots and API-side effects |
| `test_rag.py` | BM25 retrieval result relevance |
| `test_services.py` | CRM API-key boundary, fixture response shape, coverage and browser static health |

Run all tests:

```powershell
python -m pytest -q tests
```

Run narrower suites:

```powershell
python -m pytest -q tests/test_guardrails.py
python -m pytest -q tests/test_tools.py
python -m pytest -q tests/test_rag.py
```

Keep tests deterministic. Reset the shared mock store in fixtures. Add negative security cases for
every new write tool, especially absent/mismatched confirmations, unverified accounts, repeated PIN
failure and backend errors. Current tests do not exercise a real microphone, real LLM behavior,
LiveKit SIP, concurrent calls, provider failover or end-to-end latency.
