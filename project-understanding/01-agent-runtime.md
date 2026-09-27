# 01 — Agent runtime

## Purpose

`agent/` connects LiveKit's real-time audio session to the telecom business operations. It builds a
call-scoped session, chooses STT/LLM/TTS providers, applies policy before reasoning, exposes typed
tools, and emits telemetry.

## Call path and files

1. `main.py` registers the named LiveKit worker and connects to a room.
2. It builds an `AgentSession` using Silero VAD, STT, LLM, TTS, turn detection and interruption
   settings.
3. `support_agent.py` instantiates the call's `CallState`, tools and memory. The approved greeting
   is sent directly to TTS.
4. On final user transcript, the agent records an affirmative response for a pending write and
   appends trusted system context with injection/topic/frustration findings.
5. `ToolExecutor` handles the operation and checks identity/confirmation before any mutation.
6. LiveKit streams the assistant reply to TTS and publishes audio to the caller.
7. At call end, the worker records outcome metrics and optionally stores a redacted summary.

| File | Responsibility |
|---|---|
| `main.py` | Worker entrypoint, session wiring, metrics events and room lifecycle |
| `config.py` | Typed environment-backed settings |
| `providers.py` | STT, LLM, TTS factories and provider fallbacks |
| `support_agent.py` | LiveKit Agent and function-tool wrappers |
| `state.py` | Conversation stage, identity state and pending action |
| `guardrails.py` | Input screening, PII masking and confirmation parsing |
| `backend.py` | `TelecomBackend` interface, HTTP and in-process adapters |
| `rag.py` | KB chunking and retriever adapters |
| `memory.py` | In-process or optional Redis/Postgres caller history |
| `telemetry.py` | Prometheus metrics and OpenTelemetry setup |

## Conversation state

The state model includes greeting, verification, intent, resolution, wrap-up, transferred and ended
stages. Account identity and verification are call-scoped. `PendingAction` binds the operation to
its exact parameters and expiration, protecting against changed tool arguments on confirmation.

## Provider configuration

The root `.env.example` lists the settings. The default provider chain is Azure OpenAI, Deepgram,
and ElevenLabs with configured alternatives as fallbacks. At least one usable provider for each
LLM, STT and TTS is needed to place a real voice call. The unit tests use an in-process backend and
do not need cloud credentials.

## Safety invariants

- PINs must not enter long-term memory, logs or customer-facing output.
- Never trust model intent alone to authorize a write.
- Don't expose full customer data to the model when a reduced response is sufficient.
- PII should be redacted from support summaries and external telemetry.
- If verification or external provider operations fail, surface a bounded error and offer a human.

## Validate

```powershell
python -m compileall -q agent
python -c "import agent.main; print('agent import OK')"
python -m pytest -q tests/test_guardrails.py tests/test_tools.py tests/test_rag.py
```

Run `python -m agent.main dev` only after LiveKit and speech/model providers are configured.
See the source [agent README](../agent/README.md).
