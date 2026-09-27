# 09 — Infrastructure overview

## Local Compose topology

`docker-compose.yml` brings up LiveKit, Redis, ChromaDB, mock CRM, web API and agent; SIP and
Prometheus/Grafana are optional profiles. Persistent volumes hold Chroma and Redis data. The same
Python image is used for worker and API containers.

```powershell
Copy-Item .env.example .env
docker compose config
docker compose up --build
```

Use `docker compose --profile sip up` for the optional SIP service, and
`docker compose --profile observability up` for Prometheus/Grafana. The container network uses
service DNS (for example, `ws://livekit:7880` and `http://crm:8001`); the browser uses a
host-reachable LiveKit URL.

## Important files

- `infra/Dockerfile`: Python runtime image.
- `docker-compose.yml`: local multi-service environment.
- `infra/livekit/`: local LiveKit configuration.
- `infra/sip/`: SIP service template and dispatch helper inputs.
- `infra/k8s/`: AKS worker and Chroma examples.

## Production gaps

The Compose and Kubernetes files are starting points only. Replace development secrets/passwords,
configure Key Vault/workload identity, TLS, ingress and media UDP ports, health checks, backups,
network policies, scaling and durable CRM/payment services. A single Chroma instance is not
high-availability. CPU-only autoscaling does not guarantee call capacity.

## Validate

```powershell
docker compose config
docker compose up -d livekit redis chroma crm
docker compose ps
```

See the [infrastructure source README](../infra/README.md).
