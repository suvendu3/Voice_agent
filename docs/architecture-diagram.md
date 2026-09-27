# Architecture Diagram

This document visualizes the telecom voice agent at two levels: its runtime architecture and the relationships between its main application components. The diagrams describe the current repository implementation and local deployment configuration.

## Application Architecture

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart TD
    subgraph Channels["Caller Channels"]
        Browser["Browser voice client"]
        Caller["PSTN or SIP caller"]
    end
    subgraph Access["Connection Layer"]
        WebApi["FastAPI token and dispatch API"]
        Sip["LiveKit SIP service"]
    end
    subgraph Media["Realtime Media"]
        LiveKit["LiveKit media server"]
    end
    subgraph AgentRuntime["Agent Runtime"]
        Worker["LiveKit Python worker"]
        Pipeline["VAD STT LLM TTS pipeline"]
        Safety["Conversation state and guardrails"]
        Tools["Typed business tools"]
        Retrieval["Knowledge retrieval"]
    end
    subgraph Services["Business Services"]
        Crm["Mock CRM FastAPI"]
        Documents["Plan coverage roaming and billing docs"]
    end
    subgraph StateStores["Session and Knowledge Storage"]
        Redis[("Redis session memory")]
        Chroma[("ChromaDB vector store")]
        Postgres[("Optional Postgres history")]
    end
    subgraph Providers["Speech and Model Providers"]
        Speech["Streaming STT and TTS providers"]
        Model["Azure OpenAI or OpenAI"]
    end
    subgraph Telemetry["Observability"]
        Metrics["Prometheus metrics and OTel traces"]
        Dashboard["Grafana dashboards"]
    end

    Browser -->|"requests room token"| WebApi
    WebApi -->|"creates room and dispatch"| LiveKit
    Browser -->|"WebRTC audio"| LiveKit
    Caller -->|"PSTN audio"| Sip
    Sip -->|"SIP audio"| LiveKit
    LiveKit -->|"audio and participant events"| Worker
    Worker -->|"starts session"| Pipeline
    Pipeline -->|"transcript and response turns"| Safety
    Safety -->|"authorized tool calls"| Tools
    Pipeline -->|"streaming speech and model requests"| Speech
    Pipeline -->|"reasoning and response generation"| Model
    Tools -->|"account and transaction requests"| Crm
    Tools -->|"retrieve supporting facts"| Retrieval
    Retrieval -->|"semantic search"| Chroma
    Retrieval -->|"reads source content"| Documents
    Worker -->|"session context"| Redis
    Worker -->|"optional caller history"| Postgres
    Worker -->|"latency call and tool telemetry"| Metrics
    Metrics -->|"scraped metrics and traces"| Dashboard
    Pipeline -->|"audio response"| LiveKit
    LiveKit -->|"WebRTC or SIP audio"| Browser
    LiveKit -->|"PSTN audio"| Caller
```

### Technology Stack Summary

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| Browser client | JavaScript and LiveKit client SDK | Repository version | Browser microphone and WebRTC voice testing |
| Token and dispatch API | FastAPI and LiveKit Python SDK | Python 3.12 environment | Creates rooms, dispatches agents, and issues scoped tokens |
| Media and telephony | LiveKit Server and LiveKit SIP | Server 1.9.2; SIP image configured as latest | WebRTC media and SIP trunk connectivity |
| Agent runtime | LiveKit Agents for Python | Dependency configured in project | Voice sessions, turn handling, tool orchestration |
| Voice processing | Silero VAD and LiveKit turn detection | Runtime configuration | Speech detection, endpointing, and barge-in |
| Speech services | Deepgram and ElevenLabs with configured alternatives | Provider configuration | Streaming speech recognition and synthesis |
| LLM | Azure OpenAI or OpenAI | Deployment configured by environment | Intent reasoning and natural-language response generation |
| Business API | FastAPI mock CRM | API version 1.0 | Customer, plans, coverage, appointments, payments, tickets, and transfers |
| Knowledge retrieval | ChromaDB with BM25 fallback | Chroma 1.5.9 | Local persistent semantic search and retrieval |
| Session memory | Redis | Redis 7 | Session and caller context storage |
| Observability | OpenTelemetry, Prometheus, and Grafana | Prometheus 2.54.1; Grafana 11.2.0 | Traces, operational metrics, and dashboards |
| Optional history store | PostgreSQL with pgvector adapter | Environment dependent | Optional shared history or vector retrieval deployment |

### Data Storage & External Services

ChromaDB stores the locally ingested telecom knowledge base and can be configured as a shared HTTP service for containerized deployments; retrieval falls back to BM25 when the vector store is empty or unavailable. Redis supports session memory, while Postgres and pgvector are optional adapters rather than required local services. The mock CRM is a separate FastAPI service backed by in-memory sample data. LiveKit handles the real-time media plane, while configured STT, LLM, and TTS providers supply speech recognition, reasoning, and audio synthesis. Prometheus and OpenTelemetry collect runtime measurements for Grafana dashboards.

### Key Architectural Decisions

- A framework-agnostic `ToolExecutor` owns identity checks and explicit confirmation for write operations, rather than relying on the LLM to enforce authorization.
- The browser obtains a short-lived, room-scoped LiveKit token from the server; provider credentials remain server-side.
- The local Compose stack is a development configuration. Multiple agent workers, shared state, provider quotas, and public SIP networking must be configured and load-tested for production capacity.

## Component Relationships

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart LR
    subgraph PresentationLayer["Presentation"]
        cWebClient["Browser client"]
        cTokenApi["Token and dispatch API"]
    end
    subgraph AgentLayer["Agent Orchestration"]
        cEntrypoint["Worker entrypoint"]
        cSession["LiveKit agent session"]
        cSupportAgent["Telecom support agent"]
        cCallState["Call state machine"]
        cPrompt["System prompt"]
    end
    subgraph BusinessLayer["Business Logic"]
        cToolExecutor["Tool executor"]
        cBackend["Telecom backend interface"]
        cCrmClient["Mock CRM backend adapter"]
        cGuardrails["Input and output safety"]
    end
    subgraph KnowledgeLayer["Knowledge and Memory"]
        cRetriever["Retriever interface"]
        cChroma["Chroma retriever"]
        cBm25["BM25 fallback"]
        cMemory["Long term memory"]
    end
    subgraph CrossCutting["Cross Cutting Concerns"]
        cTelemetry["Metrics and tracing"]
        cProviderFactory["Provider factories"]
    end

    cWebClient -->|"requests access token"| cTokenApi
    cTokenApi -->|"creates room dispatch"| cEntrypoint
    cEntrypoint -->|"builds"| cSession
    cEntrypoint -->|"constructs"| cSupportAgent
    cSession -->|"runs turns for"| cSupportAgent
    cSupportAgent -->|"uses policy"| cPrompt
    cSupportAgent -->|"updates conversation"| cCallState
    cSupportAgent -->|"screens caller turns"| cGuardrails
    cSupportAgent -->|"invokes business actions"| cToolExecutor
    cToolExecutor -->|"checks authorization and confirmation"| cCallState
    cToolExecutor -->|"uses contract"| cBackend
    cBackend -->|"implemented by"| cCrmClient
    cToolExecutor -->|"searches knowledge"| cRetriever
    cRetriever -->|"uses primary store"| cChroma
    cRetriever -->|"falls back to"| cBm25
    cSupportAgent -->|"loads and saves history"| cMemory
    cEntrypoint -->|"configures speech and model"| cProviderFactory
    cSession -.->|"emits latency and call data"| cTelemetry
    cToolExecutor -.->|"records tool spans"| cTelemetry
    cGuardrails -.->|"records safety events"| cTelemetry
```

### Component Inventory

| Component | Layer | Type | Responsibility |
|---|---|---|---|
| Browser client | Presentation | Web client | Captures and plays voice through a LiveKit room |
| Token and dispatch API | Presentation | FastAPI routes | Creates rooms, dispatches the worker, and issues scoped participant tokens |
| Worker entrypoint | Agent orchestration | LiveKit worker | Connects the participant and assembles session dependencies |
| LiveKit agent session | Agent orchestration | Realtime session | Coordinates VAD, STT, LLM, TTS, interruption, and turn events |
| Telecom support agent | Agent orchestration | Agent class | Applies conversational behavior and exposes typed function tools |
| Call state machine | Agent orchestration | Session state | Tracks identity, intents, verification, and pending confirmations |
| System prompt | Agent orchestration | Prompt configuration | Defines the telecom support persona and response policy |
| Tool executor | Business logic | Framework-agnostic service | Enforces verification, write confirmation, result shaping, and tool telemetry |
| Telecom backend interface | Business logic | Protocol | Defines the contract between tools and replaceable business services |
| Mock CRM backend adapter | Business logic | API adapter | Connects business tools to the mock CRM HTTP API |
| Input and output safety | Business logic | Guardrail utilities | Detects unsafe input, masks PII, and supports escalation behavior |
| Retriever interface | Knowledge and memory | Protocol | Provides a replaceable asynchronous knowledge-search contract |
| Chroma retriever | Knowledge and memory | Vector-store adapter | Performs semantic retrieval from persistent ChromaDB |
| BM25 fallback | Knowledge and memory | Search adapter | Provides local lexical retrieval when vector search is unavailable |
| Long term memory | Knowledge and memory | Memory adapter | Loads and stores caller history using the configured backend |
| Provider factories | Cross cutting concerns | Configuration and factory | Builds configured STT, LLM, and TTS providers |
| Metrics and tracing | Cross cutting concerns | Telemetry | Records call, latency, tool, and guardrail measurements |
