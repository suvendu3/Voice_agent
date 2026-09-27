# Observability

The project separates metrics/operations telemetry from model/conversation quality analysis:

- Prometheus scrapes worker metrics; Grafana visualizes service health.
- OpenTelemetry spans can be exported using `OTEL_EXPORTER_OTLP_ENDPOINT`.
- LangSmith is an optional future integration for tracing/evaluation of model/tool/RAG behavior;
  no LangSmith SDK or export is enabled by default.

## Local stack

```powershell
docker compose --profile observability up -d
```

Prometheus runs at <http://localhost:9090>; Grafana at <http://localhost:3000>. The default
Grafana password is a local-development placeholder; set `GRAFANA_ADMIN_PASSWORD` before sharing
the host. Prometheus's current scrape config expects an agent target named `agent` on port 9464.
Confirm that the worker actually serves metrics at this endpoint in the selected run mode.

## Current metrics

| Metric | What it measures |
|---|---|
| `voice_active_calls` | Currently active worker calls |
| `voice_calls_total` | Completed/cancelled/failed call count by channel/outcome |
| `voice_turn_latency_seconds` | Final transcript to first agent speaking-state transition |
| `voice_stage_latency_seconds` | STT duration, LLM time-to-first-token, TTS time-to-first-byte |
| `voice_tool_calls_total` | Tool invocation count by tool/status |
| `voice_tool_latency_seconds` | Tool execution latency |
| `voice_guardrail_events_total` | Injection, off-topic, frustration and human-request triggers |
| `voice_provider_errors_total` | Reserved counter for provider errors; wire into provider callbacks |

The dashboard lives at [grafana/dashboards/voice-agent.json](grafana/dashboards/voice-agent.json)
and uses the provisioned Prometheus datasource.

## Data minimization

Metrics should contain low-cardinality labels only; never add phone, account, transcript, PIN or
payment data as labels. OTel spans should be reviewed for raw inputs/outputs and sensitive
attributes before export. Recording is disabled by default; consent, access controls and retention
are required before enabling it.

## Validation

```powershell
python -c "import json; from pathlib import Path; json.loads(Path('observability/grafana/dashboards/voice-agent.json').read_text()); print('dashboard JSON OK')"
docker compose --profile observability config
```

After the worker is running, check Prometheus targets and confirm expected metric series exist.
