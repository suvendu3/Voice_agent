# Agent prompts

`system.py` defines the voice persona, language style, conversation flow, tool policy, transfer
rules and guardrails. `GREETING` is spoken using TTS immediately on agent entry so pickup does not
wait on an LLM round trip. `PROMPT_VERSION` identifies the prompt release for trace/evaluation
correlation.

## Prompt design

- Voice output should be brief, plain English and easy to speak aloud.
- The stage flow is greeting → identity verification when needed → intent → resolution → wrap-up.
- Factual product/policy claims must be grounded in business tools or retrieved documents.
- The prompt reiterates the safety invariants but does not enforce authorization; Python does that
  in `agent/tools/executor.py`.
- The input hook adds a trusted `[SYSTEM NOTE]` containing context and guardrail findings. Do not
  pass caller-controlled text as a system message.

## Editing and validation

When changing a prompt, review it for conflicting or untestable instructions and update scenario
tests/examples if behavior changes. Keep version updates deliberate.

```powershell
python -m compileall -q agent/prompts
python -c "from agent.prompts import SYSTEM_PROMPT, GREETING; assert SYSTEM_PROMPT and GREETING"
python -m pytest -q tests
```

Before rollout, run a curated conversation evaluation set including plan facts, coverage, PIN
failure, write confirmation, prompt injection, frustrated caller and transfer failure.
