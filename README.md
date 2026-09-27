# Nova Telecom Voice Agent

English-first customer-support voice agent using LiveKit Agents, a browser WebRTC client and an
optional SIP ingress. It answers plan, coverage, roaming and billing questions; verifies accounts
before private reads; and uses typed mock APIs for plan changes, appointments, payment links,
tickets and human handoff.

> Prototype / reference implementation: mock customer data only. Do not connect real payment,
telecom, or customer systems until security, privacy, legal, and operational reviews are complete.

## Architecture and tutorial notes

See [docs/architecture.md](docs/architecture.md) for component, call-sequence and deployment
Mermaid diagrams. The supplied tutorial description confirms a LiveKit voice-agent flow built
around VAD, streaming STT/TTS, tool calls and a telecom knowledge base. This implementation uses
LiveKit Agents' native tools rather than adding LangChain as a required orchestration layer; this
keeps tool execution and interruption handling on LiveKit's streaming path. A LangChain adapter
can be added later behind `TelecomBackend` if existing chains or retrievers need reuse.

For post-launch incident handling, see the [production challenges and response plan](docs/production-challenges-and-response-plan.md),
which covers latency, voice quality, silence, turn detection, and launch-readiness evidence.

## Stack

- Media: LiveKit Server + LiveKit Agents Python, Silero VAD and multilingual turn detector.
- STT: Deepgram streaming/interim transcripts, with OpenAI transcription fallback if configured.
- LLM: Azure OpenAI GPT-4o and GPT-4o-mini fallback; OpenAI-compatible option.
- TTS: ElevenLabs Flash, with Azure Neural / OpenAI fallback.
- RAG: local persistent ChromaDB, local default embeddings, and BM25 fallback. `kb/ingest.py`
  loads the included Markdown policy documents. Set `CHROMA_HOST` to use a shared Chroma service.
- APIs: FastAPI mock CRM, billing, appointment, payment-link, ticket and transfer endpoints.
- Memory: in-process fallback; optional Redis cache and Postgres caller-history persistence.
- Observability: Prometheus metrics and OpenTelemetry OTLP traces.
- Frontend: Streamlit voice-support page embedding the existing LiveKit WebRTC client.

## Repository guide

For a complete, sequential learning path, start with [project-understanding/README.md](project-understanding/README.md).
It gathers numbered guides for each module while the source-specific READMEs remain beside their code.

| Module | Purpose | Module guide |
|---|---|---|
| `agent/` | LiveKit worker, session orchestration, providers, state, guardrails, memory and typed tools | [agent/README.md](agent/README.md) |
| `agent/prompts/` | Assistant persona and voice/system instructions | [agent/prompts/README.md](agent/prompts/README.md) |
| `agent/tools/` | Business tool executor and authorization gates | [agent/tools/README.md](agent/tools/README.md) |
| `services/mock_crm/` | Mock CRM, coverage, usage, plans, appointments, payment links, tickets | [services/mock_crm/README.md](services/mock_crm/README.md) |
| `services/web/` | Browser WebRTC test UI and scoped LiveKit token/dispatch API | [services/web/README.md](services/web/README.md) |
| `streamlit_app.py` | Streamlit wrapper for the existing real-time LiveKit voice client | Run with `streamlit run streamlit_app.py` |
| `kb/` | Knowledge documents, chunking, ChromaDB/pgvector ingestion | [kb/README.md](kb/README.md) |
| `kb/docs/` | Source-of-truth Markdown policy and plan documents | [kb/docs/README.md](kb/docs/README.md) |
| `infra/` | Docker image, LiveKit/SIP setup, Compose and AKS templates | [infra/README.md](infra/README.md) |
| `infra/k8s/` | Agent autoscaling, Chroma persistence and runtime config templates | [infra/k8s/README.md](infra/k8s/README.md) |
| `infra/livekit/`, `infra/sip/` | Local media configuration and SIP dispatch setup | [infra/livekit/README.md](infra/livekit/README.md), [infra/sip/README.md](infra/sip/README.md) |
| `observability/` | Prometheus metrics scrape config and Grafana dashboards | [observability/README.md](observability/README.md), [Grafana guide](observability/grafana/README.md) |
| `tests/` | Tool, policy, and retrieval regression tests | [tests/README.md](tests/README.md) |
| `scripts/` | SIP dispatch provisioning and local latency benchmark | [scripts/README.md](scripts/README.md) |
| `docs/` | Architecture and design notes | [docs/README.md](docs/README.md) |

## Requirements

- Python 3.12 (the checked-in virtual environment in this workspace is Python 3.12).
- Docker Desktop with Docker Compose v2.
- Provider credentials for real audio: LiveKit, Deepgram, Azure OpenAI (or OpenAI), and
  ElevenLabs (or Azure Speech). Local mock backend and RAG don't require provider credentials.
- Streamlit is installed with `requirements.txt` for the optional Streamlit frontend.

## Setup and browser voice loop

In PowerShell:

```powershell
Copy-Item .env.example .env
# Edit .env and set LIVEKIT_API_KEY / LIVEKIT_API_SECRET to match infra/livekit/livekit.yaml.
# Add the provider keys listed below for real speech and LLM responses.
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
docker compose up -d livekit redis chroma crm
python -m kb.ingest
```

Start the browser token API in one terminal:

```powershell
uvicorn services.web.main:app --host 0.0.0.0 --port 8000
```

Start the LiveKit worker in another:

```powershell
python -m agent.main dev
```

Open <http://localhost:8000>, permit microphone access, and start a call. `devkey` / `secret` are
local-only sample credentials. If using Docker for the whole stack, copy `.env.example` to `.env`,
fill the provider credentials and run `docker compose up --build`; the browser test page is still
at <http://localhost:8000>. For container-to-container LiveKit, set `LIVEKIT_URL=ws://livekit:7880`
for the worker and `LIVEKIT_BROWSER_URL=ws://localhost:7880` for the browser.

### Streamlit voice chatbot frontend

With the browser token API, LiveKit server, agent worker, and provider credentials running, start
Streamlit in another terminal:

```powershell
streamlit run streamlit_app.py
```

Open <http://localhost:8501>. The page embeds the existing LiveKit browser client, so it uses the
same room-scoped token endpoint and real-time microphone, STT, agent, TTS, transcript, and
interruption path. The embedded client URL defaults to `http://localhost:8000/`; set
`VOICE_WEB_CLIENT_URL` to the browser-reachable URL of `services.web` when the frontend is hosted
elsewhere. Use HTTPS outside localhost so browsers permit microphone access. Streamlit is only the
UI shell; it does not replace the LiveKit media server or agent worker.

Without provider credentials, the CRM API and tool tests work, but a live voice conversation cannot
generate speech. The browser needs a secure context (localhost is allowed by modern browsers).

## Step-by-step validation

Run these checks in order. Steps 1–5 validate offline/local modules; steps 6–7 require Docker and
configured provider credentials, and step 8 additionally needs a public SIP trunk.

1. **Environment and imports**

   ```powershell
   .\.venv\Scripts\Activate.ps1
   python -m compileall -q agent services kb tests scripts streamlit_app.py
   python -c "import agent.main, services.mock_crm.main, services.web.main; print('imports OK')"
   ```

2. **Business tools and security**

   ```powershell
   python -m pytest -q tests/test_guardrails.py tests/test_tools.py
   ```

   Check PIN gating, failed attempts, explicit confirmation before writes, slot handling,
   escalation patterns, topic filtering, and PII redaction.

3. **Knowledge retrieval**

   ```powershell
   python -m kb.ingest --dry-run
   python -m kb.ingest --backend chroma
   python -c "import asyncio; from agent.rag import ChromaRetriever; print(asyncio.run(ChromaRetriever('./data/chroma').search('international roaming price')))"
   ```

   Chroma's local embedding model downloads on first use. The code can use BM25 if Chroma is empty
   or unavailable.

4. **Mock API and browser API**

   ```powershell
   python -m pytest -q tests
   ```

   The suite exercises the business store and retriever. To exercise the HTTP API directly, follow
   [services/mock_crm/README.md](services/mock_crm/README.md) and
   [services/web/README.md](services/web/README.md).

5. **Latency microbenchmark**

   ```powershell
   python scripts/latency_benchmark.py --iterations 200
   ```

   This is local tool/RAG latency only. It does not establish full voice latency or the 50-call
   capacity requirement.

6. **Local service/browser smoke test**

   ```powershell
   docker compose up -d livekit redis chroma crm
   python -m kb.ingest --backend chroma
   uvicorn services.web.main:app --port 8000
   ```

   This sequence uses the host's embedded Chroma store; run the agent locally in another terminal
   with `python -m agent.main dev`. After configuring model/STT/TTS keys, visit
   <http://localhost:8000> and test a call. For an all-container run, ingest into the shared
   Chroma service with `docker compose run --rm agent python -m kb.ingest --backend chroma`, then
   use `docker compose up --build`. To test the Streamlit shell, run `streamlit run streamlit_app.py`
   in another terminal and open <http://localhost:8501>. See module guides for troubleshooting.

7. **Observability**

   ```powershell
   docker compose --profile observability up -d
   ```

   Confirm Prometheus targets are healthy at <http://localhost:9090/targets> and open Grafana at
   <http://localhost:3000>. Dashboard panels remain empty until the worker exports metrics.

8. **PSTN/SIP**

   Use a public LiveKit endpoint and configured carrier trunk; do not use the local SIP profile as a
   public production endpoint. Follow [infra/sip/README.md](infra/sip/README.md) to provision an
   inbound dispatch rule and place a real test call.

### Mock caller accounts

| Caller phone | PIN | Seeded account |
|---|---:|---|
| `+919876543210` | `4321` | Smart 399, Bengaluru |
| `+919812345678` | `1111` | Basic 199, INR 450 due |
| `+14155550100` | `2468` | Max 599, suspended, Mumbai |

These values are fixtures only. Never copy them into a real CRM.

## Provider configuration

Copy `.env.example` to `.env`. At minimum configure:

| Variable | Purpose |
|---|---|
| `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | LiveKit Cloud or self-hosted media server |
| `DEEPGRAM_API_KEY` | Streaming STT |
| `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, deployment names | Primary/fallback LLM |
| `ELEVEN_API_KEY`, `ELEVENLABS_VOICE_ID` | Streaming TTS |
| `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION` | Optional TTS fallback |

Secrets are environment-backed for local development. In Azure, store them in Key Vault and inject
them at runtime via managed identity / CSI. Do not commit `.env`.

## SIP / phone calls

Enable the local SIP profile with `docker compose --profile sip up -d`. The example config only
starts the SIP service; an actual phone call requires a public LiveKit/SIP endpoint, carrier
credentials, a registered Twilio/Telnyx SIP trunk, inbound trunk and dispatch rule, and firewall
rules for SIP/RTP. Configure inbound routing with `infra/sip/dispatch-rules.example.json` and use
the LiveKit API / Cloud SIP setup for your account. Never expose the local development SIP endpoint
directly to the public internet.

For production PSTN, create a Twilio Elastic SIP Trunk (or Telnyx SIP connection) targeting the
LiveKit SIP URI, register its trunk credentials with LiveKit, then attach the inbound dispatch rule
to agent name `telecom-support`. For an already-configured LiveKit inbound trunk, set
`LIVEKIT_INBOUND_TRUNK_ID` and `LIVEKIT_INBOUND_NUMBERS` in the environment, then run
`python scripts/create_sip_dispatch.py`. PSTN/SIP and outbound transfer need a public routable deployment;
the local Docker setup is for browser testing.

## RAG ingestion and storage

```powershell
python -m kb.ingest --dry-run
python -m kb.ingest --backend chroma
```

The default Chroma embedding function runs locally and downloads its model on first use. The
development Docker Compose stack uses persistent Chroma server storage on `chroma-data`; worker
replicas share it using `CHROMA_HOST=chroma`. For an embedded local database, leave `CHROMA_HOST`
empty and set `CHROMA_PATH=./data/chroma`. BM25 answers are used if retrieval or Chroma fails.
Do not claim that a response is sourced from the KB when retrieval returns no relevant documents.

For the Compose stack, ingest into its shared Chroma service:

```powershell
docker compose run --rm agent python -m kb.ingest --backend chroma
```

## Guardrails and NeMo Guardrails

Deterministic application checks currently run before the LLM and at tool execution: prompt-injection
signals, topic restriction, PII redaction, frustration and human-request signals, account verification,
and a Python-enforced two-phase confirmation gate for every write. These are the required
authorization boundary; LLM instructions alone are not.

**Can NeMo Guardrails protect both input and output? Yes.** NVIDIA's
[configuration overview](https://docs.nvidia.com/nemo/guardrails/latest/configure-guardrails/overview.html)
supports separate `input` and `output` rails and Colang flows/custom actions, so it can be added to this pipeline.
An input rail can screen caller turns before they reach the reasoning model. An output rail can
validate/transform the final assistant text before TTS. Keep tool-call/control messages internal and
apply output checks only to the user-facing response.

For this real-time voice use case, NeMo is intentionally an optional addition rather than a mandatory
second LLM on every turn. LLM-backed rails may incur an additional model round trip and break the
800 ms / 1.5 s targets, especially if output is buffered until safety evaluation finishes.
Recommended rollout: start with deterministic rails and mandatory server-side write gates; add NeMo
input/output rails behind a feature flag, measure each rail's latency, and configure fail-closed for
high-risk actions. Never allow a NeMo pass result to bypass PIN verification or explicit confirmation.
Install `nemoguardrails` separately after validating its dependency compatibility with the selected
LiveKit/Python environment.

## Tests and benchmark

```powershell
python -m pytest -q tests
python scripts/latency_benchmark.py --iterations 200
```

The benchmark measures local in-process tool/RAG latency, not full speech-to-speech response time.
Real end-to-end P50/P95 must be measured against the selected cloud region, provider accounts and
carrier path. Provider errors, external model latency and Chroma model warm-up change results.

## Observability and recording

`/metrics` exposes tool counts/latencies and active calls; set `OTEL_EXPORTER_OTLP_ENDPOINT` to send
traces. `docker compose --profile observability up -d` starts Prometheus and Grafana on ports 9090
and 3000. Do not enable call recordings until the caller notice/consent flow, encryption, role-based
access, retention/deletion, and applicable DPDP/GDPR assessments are in place. The prototype defaults
to recording disabled and stores only redacted call summaries in long-term memory.

## AKS / Azure

1. Build `infra/Dockerfile`, push it to Azure Container Registry.
2. Deploy LiveKit and the agent/API to AKS using `infra/k8s/`; expose LiveKit WebRTC/SIP through
   appropriately configured public load balancers and secure ingress.
3. Use Key Vault with workload identity / Secrets Store CSI; no secret literals in manifests.
4. Use shared/persistent Chroma, Redis and Postgres services, then ingest the approved knowledge docs.
5. Configure TLS, network policies, call recording consent, retention/deletion and alarms.
6. Load test 50 concurrent sessions and confirm provider quotas before accepting production traffic.

The provided manifests are templates, not an audited production landing zone.

## Example conversations

**Plan inquiry**

> Caller: What do I get for 399 rupees?  
> Asha: The Smart 399 plan includes two gigabytes of high-speed data a day, unlimited calls, and 5G where available. Would you like me to check coverage at your PIN code?

**Coverage**

> Caller: Is 5G available in Bengaluru?  
> Asha: Bengaluru has 5G coverage in many areas. If you share your six-digit PIN code, I can check the local coverage more precisely.

**Plan change**

> Caller: Move me to Max 599.  
> Asha: I can help with that. First, please tell me your four-digit account PIN.  
> Caller: 4321.  
> Asha: You're verified. Max 599 is 599 rupees for 28 days. Shall I change your plan now?  
> Caller: Yes.  
> Asha: Done. Your plan has been changed to Max 599.

**Payment link**

> Caller: I want to pay my bill.  
> Asha: I can send a secure payment link by SMS. First, please tell me your four-digit account PIN.  
> Caller: 1111.  
> Asha: You're verified, and 450 rupees is due. Shall I text a secure payment link to your number ending in 5678?  
> Caller: Yes, send it.  
> Asha: I've sent the link by SMS. It will expire in 30 minutes.

**Escalation**

> Caller: This is ridiculous. Let me speak to a person.  
> Asha: I'm sorry this has been frustrating. I'll connect you with a support specialist now.

## Indicative cost per 1,000 minutes

Actual prices vary by region, negotiated rates, voice/model choice, interruption rate, and whether
the call is PSTN or browser WebRTC. For planning only (USD, not a quote):

| Component | Indicative range / 1,000 min |
|---|---:|
| LiveKit Cloud media (self-hosted infrastructure excluded) | $0–$100 |
| PSTN inbound minutes (carrier, country-specific) | $5–$40 |
| Streaming STT | $40–$100 |
| GPT-4o-class LLM, short voice turns/tool use | $30–$150 |
| Streaming TTS (roughly 8k–15k spoken chars) | $20–$100 |
| Chroma, Redis/Postgres, observability and compute | $10–$80 |
| **Approximate total** | **$105–$570** |

These are broad budgeting bands, not live vendor quotes. Browser calls avoid PSTN charges. Validate
against current provider price sheets and measured tokens/audio characters before budgeting.

## Risks and follow-up

- Mock account data and payment links must be replaced with authenticated services and idempotent
  business APIs; payment-link creation should accept idempotency keys.
- This in-memory mock backend is not durable or transactionally safe for multiple replicas.
- Speech recognition of PINs is error-prone; real deployment should prefer DTMF/secure verification
  and never persist PIN transcripts.
- Input/output classifiers can add latency and false positives/negatives; measure and review them.
- Call transcripts/recordings contain personal data; configure consent, minimization, retention and
  erasure workflows before persistence.
- Add multilingual transcripts/prompts, improved identity verification, red-team tests, provider
  circuit breakers, contact-center transfer validation, and realistic concurrency/load testing.
