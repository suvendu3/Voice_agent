# Design documentation

`architecture.md` describes the target topology, sequence, trust boundaries, local deployment and
AKS direction. The repository root README is the setup and operator guide; module-specific guides
live beside their implementation.

`production-challenges-and-response-plan.md` turns the latency, voice quality, silence, and turn
detection challenges into an incident register, response runbooks, and production-readiness gates.

When updating the system, keep diagrams and documentation aligned with the actual code and Compose /
Kubernetes configuration. Mark performance/capacity estimates as targets unless measured in the
deployed region. Architecture docs do not replace threat modelling, compliance review or deployment
runbooks.
