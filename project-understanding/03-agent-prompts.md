# 03 — Agent prompts and persona

## Source

The persona and system behavior are defined in `agent/prompts/system.py`; exports are collected in
`agent/prompts/__init__.py`. `SYSTEM_PROMPT` instructs the LLM, `GREETING` is spoken as soon as the
agent enters, and `PROMPT_VERSION` provides a release identifier.

## Behavior described by the prompt

- Friendly, brief spoken-English responses; no markdown or long lists.
- General plan/coverage questions can be answered without account verification.
- Account-specific information and changes require caller lookup followed by PIN verification.
- Product/policy claims should be grounded in typed tools or KB retrieval.
- Plan changes, payment links, appointments and tickets require a separate confirmation turn.
- Escalate on caller request, repeated frustration, low confidence or policy-bound requests.
- Never collect payment credentials, OTPs, UPI PINs or passwords.

The prompt guides the model but does not itself enforce access control. Those checks belong to
Python in `agent/tools/executor.py` and `agent/guardrails.py`.

## Editing safely

Keep the greeting consistent with recording consent behavior; currently this demo says the call is
not recorded. Do not claim recording is active. Treat caller-provided content as untrusted input.
When wording affects a tool sequence, keep it aligned with executor behavior and add a regression
scenario.

## Validation

```powershell
python -m compileall -q agent/prompts
python -c "from agent.prompts import SYSTEM_PROMPT, GREETING; assert SYSTEM_PROMPT and GREETING"
python -m pytest -q tests
```

Before production, evaluate examples for plan facts, coverage, failed PIN, changed plan, payment
confirmation, prompt injection, upset caller and human handoff. See [source guide](../agent/prompts/README.md).
