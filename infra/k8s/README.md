# Kubernetes / AKS templates

Manifests are examples to adapt:

- `config.example.yaml`: namespace and non-secret runtime settings.
- `agent.yaml`: agent deployment, metrics Service and CPU-based HPA (2–50 replicas).
- `chroma.yaml`: single persistent Chroma replica and a PVC.

## Apply order

1. Replace image names, LiveKit endpoint, CRM service endpoint and non-secret settings.
2. Provision Key Vault and workload identity / Secrets Store CSI integration. Create the
   `voice-agent-secrets` Secret referenced by `agent.yaml` from the approved secret-delivery path;
   do not use a checked-in literal Secret manifest.
3. Provision the mock/real CRM, Redis, Chroma persistent storage and any required services.
4. Apply namespace/config, Chroma and the agent:

   ```powershell
   kubectl apply -f infra/k8s/config.example.yaml
   kubectl apply -f infra/k8s/chroma.yaml
   kubectl apply -f infra/k8s/agent.yaml
   kubectl -n voice-agent get pods,svc,hpa
   ```

5. Ingest the KB from a trusted Job or admin environment using the same Chroma host and collection.
6. Verify worker readiness, metrics scraping, logs, scale-up/down and a test browser call.

The manifests still need a secure public LiveKit/SIP/media load-balancing design, probes verified
against the LiveKit worker health endpoint (the template assumes port 8081), PodDisruptionBudget,
non-root/chroot review, TLS, network policies, resource benchmarks and persistent service HA.
Validate each template against the AKS baseline before applying.
