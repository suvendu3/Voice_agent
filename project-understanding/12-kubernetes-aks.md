# 12 — Kubernetes and AKS templates

## Manifest set

- `infra/k8s/config.example.yaml`: namespace and non-secret environment config.
- `infra/k8s/chroma.yaml`: one Chroma deployment, service and persistent volume claim.
- `infra/k8s/agent.yaml`: worker deployment, metrics service and CPU-based HPA from 2 to 50.

The HPA maximum is a configuration ceiling, not evidence that 50 simultaneous calls fit the cluster.
Benchmark resource use and provider quotas. Chroma uses one PVC-backed replica and is not highly
available or a horizontally scalable vector service.

## Apply workflow

Replace image, endpoints and runtime config; integrate Key Vault and workload identity/CSI for
secrets. Then apply the manifests in order:

```powershell
kubectl apply -f infra/k8s/config.example.yaml
kubectl apply -f infra/k8s/chroma.yaml
kubectl apply -f infra/k8s/agent.yaml
kubectl -n voice-agent get pods,svc,hpa
```

Provision CRM/Redis and public LiveKit/SIP/media networking separately. Ingest approved KB into
the same Chroma instance referenced by the agent.

## Validate before use

The worker health probe currently assumes port 8081; verify the actual LiveKit worker health
endpoint and configure it explicitly before relying on probe status. Also add PodDisruptionBudget,
TLS/ingress, network policies, least privilege, image scanning, persistent-service HA, backup,
resource requests/load test and availability-zone strategy.

See [module guide](../infra/k8s/README.md).
