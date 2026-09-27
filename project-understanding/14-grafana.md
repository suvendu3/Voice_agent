# 14 — Grafana dashboards

## Provisioning files

- `observability/grafana/provisioning/datasources/prometheus.yaml` configures Prometheus as a
  datasource at `http://prometheus:9090`.
- `observability/grafana/provisioning/dashboards/dashboard.yaml` loads JSON dashboards from the
  mounted dashboard directory.
- `observability/grafana/dashboards/voice-agent.json` panels show active calls, call rate, tool
  latency, stage latency, tool errors and guardrail events.

## Run and inspect

```powershell
docker compose --profile observability up -d
```

Open Grafana at <http://localhost:3000> and Prometheus targets at <http://localhost:9090/targets>.
Set `GRAFANA_ADMIN_PASSWORD` before sharing the machine; the Compose default is development-only.
Panels remain empty if the agent metrics endpoint is not reachable or no calls have occurred.

## Maintain

Dashboard PromQL metric names and labels must stay aligned with `agent/telemetry.py`. Validate
dashboard JSON and YAML after changes. Restrict Grafana access and avoid exposing secrets or
high-cardinality caller attributes in panels.

See [Grafana source guide](../observability/grafana/README.md).
