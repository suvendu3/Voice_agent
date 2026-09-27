# Production Challenges and Response Plan

This runbook converts the production challenges in the supplied image into incident handling steps for the telecom voice agent. It covers latency, voice quality, silence, and turn detection. Current controls are implementation features, not proof of production readiness; real-provider, SIP, and load tests are still required.

## Issue statement

Callers may experience slow responses, unclear audio, prolonged silence, or incorrect turn boundaries. These failures can erode trust, interrupt support, or cause a caller to repeat a request. The affected path is caller audio through LiveKit, VAD/turn detection, STT, agent/tools/LLM, TTS, and returned audio.

## Challenge response matrix

| Challenge | Detect and measure | Immediate response | Prevention and owner |
|---|---|---|---|
| **High latency** | Track final-transcript-to-first-audio P50/P95/P99 and stage timings for STT finalization, tools, LLM first token, and TTS first audio. Separate browser and SIP. | Identify the slow stage and provider/region. Use a tested fallback or reduce admission; give a brief truthful progress update. Offer a human or callback when the call cannot proceed. Never retry a non-idempotent write blindly. | Baseline and load-test the whole path; tune endpointing, prompt/retrieval size, provider region, and worker capacity from traces. Owner: voice platform and provider owners. |
| **Poor voice quality** | Monitor media errors, reconnects, packet loss/jitter, codec/sample-rate mismatches, synthesis failures, caller repeats, hangups, and escalations. | Scope the issue by channel, provider, voice, and release. Verify media formats. Switch only to a tested fallback; offer human support if speech remains unintelligible. | Maintain a representative audio regression set and human listening review; stage voice/provider changes and keep rollback ready. Record calls only with approved consent, access, and retention controls. Owner: voice platform and conversational QA. |
| **Silence or long pauses** | Measure time to first agent audio, gaps in output, provider/tool timeouts, silent sessions, and caller disconnects during processing. | Check media/session health and identify a stalled stage. Give a truthful status prompt if work is continuing. On timeout, stop waiting and offer transfer/callback; do not claim a write succeeded until its result is known. | Use bounded deadlines, cancellation and retries; test stalled providers and media loss. Add a no-progress watchdog based on measured baselines. Owner: agent runtime. |
| **Incorrect turn detection** | Track early/late endpointing, barge-in cancellation, overlap, repeated utterances, and “I wasn't finished” feedback by channel, noise, and release. | Determine whether endpointing or interruption handling is at fault. Check VAD settings and media framing; roll back a correlated regression. Offer human support when callers are repeatedly cut off. | Test a labeled corpus with pauses, accents, disfluencies, noise, and barge-in. Tune with replay and staged calls. Keep write-action confirmation independent: ambiguous speech must never authorize a write. Owner: agent runtime and speech engineering. |

## Severity and response

| Severity | Example | Response |
|---|---|---|
| SEV-1 | Calls broadly fail or callers cannot hear any response; authorization may be bypassed | Page on-call, declare incident, route callers to human support, disable risky writes if completion is uncertain, and preserve privacy-safe telemetry |
| SEV-2 | Major provider/region degradation or widespread voice-quality/turn failures | Page voice-platform owner, switch to an approved fallback or reduce traffic, and offer callback/human support |
| SEV-3 | Isolated recoverable poor turns | Capture a privacy-safe session identifier, investigate the affected stage, and track corrective work |

1. **Detect and scope:** Confirm user impact with a synthetic call; identify channel, region, provider, and release.
2. **Mitigate:** Use a tested fallback, rollback, admission reduction, or human/callback route. Never guess that a tool write completed.
3. **Communicate:** Give support teams factual caller guidance. Do not include secrets, PINs, payment data, phone numbers, or raw sensitive transcripts in tickets or metric labels.
4. **Recover:** Validate with synthetic and human-observed calls across the affected channel before restoring traffic.
5. **Review:** Record timeline, contributing factors, detection gaps, owner-assigned corrective actions, and due dates without blame.

## Launch readiness gates

- **Latency:** Measured end-to-end stage distribution in target regions and channels; agreed SLO and alert thresholds. The 800 ms P50 / 1.5 s P95 values are goals, not verified results.
- **Voice quality:** Regression evidence for supported codecs, voices, devices, representative accents, and noisy conditions.
- **Silence recovery:** Verified provider/tool deadlines, cancellation, no-progress handling, and caller-facing fallback.
- **Turn detection:** Replay and staged-call evidence for endpointing, overlap, interruption, and caller resumption.
- **Resilience:** Provider outage/rate-limit tests and proof that failures do not duplicate business writes.
- **Privacy and security:** Approved recording/transcript consent and retention, PII redaction, secret handling, and identity/write authorization review.
- **Capacity and operations:** Load test at expected concurrency with headroom; named on-call owners, dashboards, alerts, runbooks, rollback, and support communications.

The existing code exports turn/stage, tool, call, provider-error, and guardrail metrics for Prometheus/OpenTelemetry. Confirm scrape and dashboard availability in the target deployment before using these for paging. Keep recording disabled unless an approved purpose and controls exist.

## Follow-up issue checklist

- [ ] Latency: record baseline percentiles, slow stages, owner, and mitigation.
- [ ] Voice quality: identify the affected channel/provider/codec and attach privacy-safe test evidence.
- [ ] Silence: reproduce a stalled path and verify timeout and caller recovery.
- [ ] Turn detection: reproduce early/late endpointing and verify barge-in and confirmation behavior.
- [ ] Production gates: attach load, resilience, privacy, and rollback evidence before launch approval.

## Related documentation

- [Architecture](architecture.md)
- [Observability](../observability/README.md)
- [Project setup and validation](../README.md)
