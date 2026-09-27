# Nova Telecom voice agent architecture

## Component view

```mermaid
flowchart LR
  Caller[Caller: PSTN/SIP or browser] -->|SIP / WebRTC audio| LK[LiveKit media server]
  Carrier[Twilio SIP trunk] <-->|SIP| SIP[LiveKit SIP service]
  SIP <--> LK
  LK --> Worker[LiveKit Python worker]
  Worker --> VAD[Silero VAD + turn detector]
  Worker --> STT[Deepgram streaming STT]
  Worker --> Orchestrator[LiveKit Agent: state, short memory, guardrails]
  Orchestrator --> LLM[Azure OpenAI GPT-4o; GPT-4o-mini fallback]
  Orchestrator --> TTS[ElevenLabs streaming TTS; Azure TTS fallback]
  TTS -->|WebRTC audio| LK
  Orchestrator --> Tools[Typed TelecomBackend tools]
  Tools --> CRM[Mock CRM / billing / calendar / payments API]
  Orchestrator --> RAG[ChromaDB vector retrieval]
  RAG --> Docs[Plan, coverage, roaming, billing and policy docs]
  Orchestrator --> Memory[Redis session cache / optional Postgres history]
  Worker --> Obs[OTel traces + Prometheus metrics]
  Obs --> Grafana[Grafana dashboards]
  Caller -->|browser mic| Web[Browser test client]
  Web -->|short-lived room token| WebAPI[FastAPI token/dispatch API]
  WebAPI --> LK
```

## Call sequence

```mermaid
sequenceDiagram
  participant C as Caller
  participant L as LiveKit
  participant A as Voice agent
  participant S as STT / VAD
  participant M as LLM
  participant T as Telecom tools
  participant R as ChromaDB
  participant V as TTS
  C->>L: WebRTC or SIP audio
  L->>S: Live audio frames
  S-->>A: Partial and final transcript; end-of-turn
  A->>A: Input safety, session state, pending confirmation
  A->>M: Conversation + system policy
  M->>T: Typed function call (if needed)
  T->>T: Verify caller / read data / confirmation gate for writes
  T-->>M: Structured result (tool output stays internal)
  M->>R: Search plans/policies when needed
  R-->>M: Relevant snippets, with document citations
  M-->>A: Assistant response stream
  A->>V: Spoken response; interruption cancels current generation
  V-->>L: Audio frames
  L-->>C: Low-latency audio
```

## Local deployment

```mermaid
flowchart TB
  Browser[Browser client :8000] --> LiveKit[LiveKit :7880 / WebRTC UDP]
  Browser --> Token[FastAPI token service]
  SIPCarrier[Twilio or Telnyx] --> SIP[LiveKit SIP :5060]
  SIP --> LiveKit
  LiveKit --> Agent[Agent worker]
  Agent --> Mock[Mock CRM :8001]
  Agent --> Chroma[ChromaDB :8002, persistent volume]
  Agent --> Redis[Redis, optional caller memory]
  Agent --> Prom[Prometheus :9090]
  Prom --> Grafana[Grafana :3000]
```

## Trust boundaries and safety

- The browser receives only a short-lived room-scoped participant token. Provider and LiveKit
  credentials remain server-side.
- Account data requires a successful PIN verification. Plan changes, appointment bookings and
  payment-link creation use a second, explicit caller confirmation enforced in Python.
- Never collect card numbers, CVV, UPI PIN or OTP by voice. Payment API responses do not expose
  the payment URL to the model; the payment service sends the SMS itself.
- PII is redacted from support summaries, tickets, and logs. Persistent call recording is disabled
  by default; recording needs consent, retention and access controls before production enablement.
- ChromaDB is local and persistent in development. Production replicas must use the shared Chroma
  HTTP service or another supported shared store; do not use separate unseeded ephemeral indexes.
- NeMo Guardrails is suitable for input and output rails. It is an optional policy layer, not a
  substitute for deterministic verification and write authorization. Synchronous LLM-backed output
  rails can add latency; see the README trade-off.

## Capacity and latency

The 800 ms P50 / 1.5 s P95 goals are design targets, not guarantees. A full PSTN turn includes
carrier, media, endpointing, STT finalization, LLM time-to-first-token and TTS time-to-first-audio.
Measure these separately in the target region with real provider accounts. For 50 concurrent calls,
run multiple agent workers, size LiveKit/SIP and provider quotas, use shared Chroma and Redis, and
load-test speech overlap, reconnects and failover. The included local Docker profile is a functional
development stack, not a 50-call production deployment.

## Azure / AKS deployment

Build and push the same worker/API image to ACR, deploy LiveKit and SIP on AKS with public UDP
load-balancer ports, and use managed Redis plus persistent/shared Chroma. Put credentials in
Key Vault and mount through the Secrets Store CSI driver; do not commit `.env`. The Kubernetes
examples are a starting point and require site-specific TLS, network, identity, autoscaling and
availability-zone review before production.
