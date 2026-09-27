# Grafana provisioning

This folder provisions the Prometheus datasource, dashboard provider and voice-agent dashboard
for the local Grafana service.

- `provisioning/datasources/prometheus.yaml`: points Grafana at `http://prometheus:9090`.
- `provisioning/dashboards/dashboard.yaml`: loads dashboards from `/var/lib/grafana/dashboards`.
- `dashboards/voice-agent.json`: calls, latency, tool failures and guardrail events.

The dashboard is read-only by provisioning. Query names depend on `agent/telemetry.py` and
Prometheus scrape labels; update dashboards when metric names or labels change. Validate JSON with
Python before restarting Grafana. Secure Grafana with a unique admin password and restrict access
before using outside a local machine.
