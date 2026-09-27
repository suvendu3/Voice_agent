# Project Understanding Guide

This folder is the ordered reading path for understanding the complete voice-agent repository.
Each numbered guide explains one project area: what it owns, how requests flow through it, the
important files and interfaces, how to validate it, and what is not production-ready.

## Read in order

| Order | Guide | Project area |
|---:|---|---|
| 00 | [System overview](00-system-overview.md) | Product scope, runtime flow, trust boundaries |
| 01 | [Agent runtime](01-agent-runtime.md) | LiveKit worker, state, providers, memory |
| 02 | [Agent tools](02-agent-tools.md) | Typed business tools and write authorization |
| 03 | [Agent prompts](03-agent-prompts.md) | Persona and conversation policy |
| 04 | [Services overview](04-services-overview.md) | HTTP services map |
| 05 | [Mock CRM service](05-service-mock-crm.md) | CRM, billing, appointments, payment mock |
| 06 | [Browser service](06-service-web-client.md) | WebRTC test UI and LiveKit token API |
| 07 | [Knowledge base](07-knowledge-base.md) | ChromaDB, pgvector, BM25, ingestion |
| 08 | [Knowledge documents](08-kb-source-documents.md) | Source policy/product documents |
| 09 | [Infrastructure](09-infrastructure.md) | Docker and environment topology |
| 10 | [LiveKit media](10-livekit-media.md) | Local media-server configuration |
| 11 | [SIP and PSTN](11-sip-telephony.md) | Carrier ingress and human transfer |
| 12 | [Kubernetes and AKS](12-kubernetes-aks.md) | Worker scaling and deployment templates |
| 13 | [Observability](13-observability.md) | Prometheus metrics and OpenTelemetry |
| 14 | [Grafana](14-grafana.md) | Provisioning and operational dashboard |
| 15 | [Tests](15-tests.md) | What the suite verifies and misses |
| 16 | [Scripts](16-scripts.md) | Benchmark and SIP provisioning |
| 17 | [Design documentation](17-design-docs.md) | Architecture artifact and documentation workflow |

For operational response to latency, voice quality, silence, and turn-detection incidents, see the
[production challenges and response plan](../docs/production-challenges-and-response-plan.md).

## Validation path

From the repository root, activate `.venv` and proceed step by step:

```powershell
python -m compileall -q agent services kb tests scripts
python -c "import agent.main, services.mock_crm.main, services.web.main; print('imports OK')"
python -m pytest -q tests
python -m kb.ingest --dry-run
python -m kb.ingest --backend chroma
python scripts/latency_benchmark.py --iterations 50
```

For live voice, start the local infrastructure and agent after setting valid LiveKit, STT, LLM and
TTS credentials. PSTN testing additionally requires a public SIP endpoint and configured carrier.
See the root [README](../README.md) for setup instructions and [architecture](../docs/architecture.md)
for the Mermaid diagrams.

## Relationship to module READMEs

The original `README.md` files remain beside their modules and are the closest-to-code reference.
The numbered files here copy and organize their explanations into one sequential learning path;
update both the source module guide and its numbered companion when behavior or interfaces change.
