# 13 — Observability

## Goals

Operational telemetry answers: are calls flowing, is the worker healthy, where is latency spent,
and which tools/providers are failing? The current project combines Prometheus metrics with
optional OpenTelemetry span export.

`agent/telemetry.py` defines active-call, call outcome, turn/stage latency, tool latency/call,
guardrail and reserved provider-error metrics. LiveKit session callbacks observe STT duration,
LLM time-to-first-token and TTS time-to-first-byte. Raw transcripts and PII should not be metric
labels or exported attributes.

## Local stack

Start Prometheus and Grafana with:

```powershell
docker compose --profile observability up -d
```

Prometheus is at port 9090 and Grafana at 3000. Set `OTEL_EXPORTER_OTLP_ENDPOINT` to export traces
to a configured collector/backend. Check the Prometheus target status before relying on dashboards.

## Privacy

Use low-cardinality labels only: tool, status, call channel or provider stage. Do not add caller ID,
account ID, PIN, transcript, payment or room name as labels. Review span content and retention
before exporting to any external observability service.

See [module guide](../observability/README.md).
