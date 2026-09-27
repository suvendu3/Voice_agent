"""OpenTelemetry tracing + Prometheus metrics."""
from __future__ import annotations

import logging
import os

from opentelemetry import trace
from prometheus_client import Counter, Gauge, Histogram, start_http_server

log = logging.getLogger("agent.telemetry")

_BUCKETS = (0.05, 0.1, 0.2, 0.3, 0.5, 0.8, 1.0, 1.5, 2.0, 3.0, 5.0)

TURN_LATENCY = Histogram("voice_turn_latency_seconds", "Final transcript to first agent speech", buckets=_BUCKETS)
STAGE_LATENCY = Histogram("voice_stage_latency_seconds", "Per-stage latency", ["stage"], buckets=_BUCKETS)
TOOL_CALLS = Counter("voice_tool_calls_total", "Tool invocations", ["tool", "status"])
TOOL_LATENCY = Histogram("voice_tool_latency_seconds", "Tool latency", ["tool"], buckets=_BUCKETS)
ACTIVE_CALLS = Gauge("voice_active_calls", "Calls in progress in this worker")
CALLS_TOTAL = Counter("voice_calls_total", "Calls handled", ["channel", "outcome"])
GUARDRAIL_EVENTS = Counter("voice_guardrail_events_total", "Guardrail triggers", ["kind"])
PROVIDER_ERRORS = Counter("voice_provider_errors_total", "STT/LLM/TTS errors", ["component", "recoverable"])
USAGE = Counter("voice_usage_total", "Billable usage units", ["kind"])

tracer = trace.get_tracer("telecom-voice-agent")
_initialized = False


def init_telemetry(service_name: str = "voice-agent", metrics_port: int | None = None) -> None:
    global _initialized
    if _initialized:
        return
    _initialized = True
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    if endpoint:
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint, insecure=True)))
        trace.set_tracer_provider(provider)
        try:  # LiveKit Agents emits its own spans (llm/tts/stt nodes) when a provider is set
            from livekit.agents.telemetry import set_tracer_provider
            set_tracer_provider(provider)
        except Exception:
            pass
        log.info("OTLP tracing -> %s", endpoint)
    if metrics_port:
        try:
            start_http_server(metrics_port)
            log.info("Prometheus metrics on :%d/metrics", metrics_port)
        except OSError as e:
            log.warning("metrics port %d unavailable: %s", metrics_port, e)
