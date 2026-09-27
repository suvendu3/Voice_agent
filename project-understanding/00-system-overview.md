# 00 — System overview

## What the system does

This repository is a prototype English-first customer-support voice agent for a fictional telecom
operator. It is designed to answer plan, coverage, roaming and billing questions; look up account
data after PIN verification; propose plan changes and appointments with explicit caller consent;
send mock payment links; create tickets; and hand off calls to a human.

The primary interactive runtime is LiveKit Agents. A browser client uses WebRTC for local testing.
PSTN calls are an optional SIP integration requiring a public LiveKit/SIP deployment and carrier
configuration.

## Request lifecycle

```text
caller speech
  -> LiveKit media room (WebRTC or SIP)
  -> Silero VAD and turn detector
  -> streaming STT transcript
  -> Python input guardrails and call state
  -> LLM reasoning and typed function tools
  -> mock/real backend and ChromaDB retrieval
  -> streaming TTS
  -> audio streamed back to caller
```

Private account reads require verified identity. Business writes use a two-phase protocol:
summarize and ask, then execute only after an affirmative caller turn and an exact matching second
tool request. These controls are in Python, not only in the system prompt.

## Main modules

- `agent/`: LiveKit worker and the call-time orchestration.
- `services/mock_crm/`: local API-compatible simulation of CRM and business systems.
- `services/web/`: browser test page plus server-side LiveKit room/token creation.
- `kb/`: plan, coverage, roaming, billing and policy documents with vector ingestion.
- `infra/`: local Compose stack and illustrative AKS/SIP configuration.
- `observability/`: Prometheus metrics, OpenTelemetry setup and Grafana provisioning.
- `tests/`: offline unit/API tests.
- `scripts/`: local benchmark and SIP dispatch provisioning utility.

## Trust and deployment boundaries

Provider keys belong in environment variables for local development and Key Vault for Azure.
Never expose API secrets in the web client. Seeded identities, PINs, fake prices, coverage and
payment links are fixtures. The repository is not approved for real customers or production
payments.

The local latency benchmark only measures mock tool and retrieval work; it does not establish the
800 ms P50, 1.5 s P95 or 50-concurrent-call goals. Those are acceptance targets requiring a
deployed, load-tested system.

## Continue reading

Read the [architecture document](../docs/architecture.md), then [agent runtime](01-agent-runtime.md),
[tools](02-agent-tools.md), [services](04-services-overview.md), and [infrastructure](09-infrastructure.md).
