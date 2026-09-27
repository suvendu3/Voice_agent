# Agent module

The `agent` package is the runtime boundary between LiveKit's real-time audio session and the
telecom capabilities. It owns the per-call state, provider configuration, prompt, memory, policy
checks, retrieval, metrics and business-tool orchestration.

## Call path

1. `main.py` connects the worker to a LiveKit room and waits for the remote participant.
2. It builds `AgentSession` with Silero VAD, streaming STT/TTS, an LLM adapter and turn detection.
3. `support_agent.py` creates a call-scoped `CallState` and `ToolExecutor`, then greets the caller.
4. Final caller transcripts are screened in `on_user_turn_completed`: injection/topic/frustration
   checks run and session context is appended to the model turn.
5. The LLM calls typed tools. The executor enforces verification and explicit write confirmation
   independently of model instructions.
6. Tool results feed the next model response, which LiveKit streams through TTS to the room.
7. Metrics and traces are emitted, and redacted call summaries may be saved to optional memory.

```text
main.py -> providers.py -> LiveKit AgentSession -> support_agent.py
                                               -> guardrails.py
                                               -> tools/executor.py -> backend.py
                                               -> rag.py
                                               -> memory.py
                                               -> telemetry.py
```

## File map

| File | Responsibility |
|---|---|
| `main.py` | Worker registration, session construction, metrics event wiring and call lifecycle |
| `config.py` | Environment-based settings; `.env` is loaded for local development |
| `providers.py` | Provider construction and STT/LLM/TTS fallback chains |
| `support_agent.py` | LiveKit `Agent`, system prompt attachment and typed function tools |
| `state.py` | Conversation stages, session fields and pending write action |
| `guardrails.py` | Deterministic input screening, PII redaction and confirmation parsing |
| `backend.py` | `TelecomBackend` abstraction, HTTP implementation and test implementation |
| `rag.py` | Markdown chunking, BM25 fallback, ChromaDB and optional pgvector retrieval |
| `memory.py` | In-process or Redis/Postgres redacted history |
| `telemetry.py` | Prometheus instruments and OpenTelemetry setup |
| `prompts/` | Persona and behavior policy |
| `tools/` | Business operation implementation and confirmation/identity enforcement |

## Security invariants

- Account-specific reads and business writes require a verified session. PIN is never stored in
  `CallState`, memory or generated customer details.
- Every write is a two-turn action. A pending action is bound to its arguments; only an affirmative
  utterance on the immediately following caller turn permits the same action to execute.
- An LLM-provided `confirmed=true` is insufficient by itself. `CallState.user_confirmed_turn` must
  also be set from the caller transcript by the application.
- Payment tool output deliberately omits the payment URL. The backend is responsible for sending
  it through the trusted SMS channel.
- Never log raw prompts/transcripts, PINs, provider secrets, or raw customer API payloads.

## Configuration

See the root `.env.example` for the full template. Common settings:

| Setting | Default / values | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `azure` / `openai` | Provider family |
| `AZURE_OPENAI_ENDPOINT`, deployment/API version | — | Azure deployments |
| `OPENAI_API_KEY` | unset | OpenAI fallback or direct provider |
| `DEEPGRAM_API_KEY` | unset | Primary streaming STT |
| `ELEVEN_API_KEY` | unset | Primary streaming TTS |
| `BACKEND_MODE` | `http` / `inprocess` | Mock service over HTTP or in-process test store |
| `RAG_BACKEND` | `chroma` / `pgvector` / other falls back to BM25 | Retrieval adapter |
| `CHROMA_HOST` | empty | Empty uses embedded persistent Chroma; set for shared Chroma |
| `REDIS_URL`, `POSTGRES_DSN` | empty | Optional long-term caller-history adapters |
| `MAX_FAILED_VERIFICATIONS` | `3` | PIN failure lockout threshold |
| `FRUSTRATION_THRESHOLD` | `2` | Escalation threshold |

## Run and validate

From the repository root with `.venv` activated:

```powershell
python -m compileall -q agent
python -c "import agent.main; print('agent imports OK')"
python -m pytest -q tests/test_guardrails.py tests/test_tools.py tests/test_rag.py
```

Run a local worker with provider keys and a reachable LiveKit server:

```powershell
python -m agent.main dev
```

The worker does not start a voice session if required STT, LLM or TTS credentials are absent.
This is expected; tool and mock API tests do not need voice provider credentials.

## Known limits

The included store is a prototype. It does not yet provide durable transactional state, real CRM
authentication, real carrier identity assertions, DTMF PIN capture, idempotency keys or recording
consent. Do not use the seeded identities for real customers.
