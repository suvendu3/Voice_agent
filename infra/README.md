# Infrastructure

Infrastructure here is a local-development baseline plus illustrative AKS configuration. It is
not a production-hardened deployment bundle.

| Path | Purpose |
|---|---|
| `Dockerfile` | Shared non-root Python image for agent and API containers |
| `../docker-compose.yml` | Local LiveKit, optional SIP, Redis, Chroma, APIs and observability |
| `livekit/` | Local media-server configuration |
| `sip/` | Local SIP service configuration and dispatch provisioning |
| `k8s/` | AKS-facing worker, HPA, Chroma and config examples |

## Local checks

```powershell
Copy-Item .env.example .env
docker compose config
docker compose up --build
```

`docker compose config` validates interpolation and Compose structure; it does not prove that
provider keys, network access, ports or container health are correct. The agent needs working
LiveKit, STT, LLM and TTS endpoints for a real voice call.

## Deployment safety

- Replace local `devkey` / `secret`, default Grafana password and all example resource names.
- Keep credentials out of images, ConfigMaps, command lines, manifests and logs. Use Key Vault and
  workload identity / CSI for AKS.
- Design UDP/TCP ingress and media port ranges for LiveKit and the SIP gateway; test in the target
  network.
- Persist Chroma data and ensure all workers query the same index. The included single-replica
  Chroma deployment is not a high-availability service.
- Configure TLS, network policies, health checks, resource requests, autoscaling, PDBs, backup and
  disaster recovery before production.
- Validate 50 concurrent calls against measured capacity and provider quotas; CPU HPA alone is not
  call-aware scaling.

See [AKS templates](k8s/README.md) and [architecture overview](../docs/architecture.md).
