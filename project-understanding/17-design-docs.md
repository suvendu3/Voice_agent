# 17 — Design documentation

## Architecture artifact

`docs/architecture.md` is the design reference for component relationships, call sequencing,
deployment boundaries, trust and latency/capacity expectations. It contains Mermaid diagrams.
The root `README.md` is the operator setup and project entry point.

## Keeping docs accurate

When changing a module, update:

1. The source README beside the module.
2. Its numbered counterpart in `project-understanding/`.
3. Root README links or setup instructions if the change affects project navigation/run steps.
4. `docs/architecture.md` if system interactions or deployment boundaries changed.
5. Tests and validation instructions when observable behavior changed.

Performance goals, privacy claims and cloud deployment instructions must describe verified behavior
or explicitly state assumptions. Architecture docs do not replace a deployment runbook, threat
model or compliance review. See [source guide](../docs/README.md).
