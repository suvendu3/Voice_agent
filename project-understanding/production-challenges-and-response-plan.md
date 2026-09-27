# Production Challenges and Response Plan

This operational issue register is based on the four challenges in the supplied production-challenges image: latency, voice quality, silence, and turn detection. It is a proposed production plan, not evidence that the current prototype has met production service levels. Establish baselines with real providers and callers before setting alert thresholds or promising SLOs.

## Production issue

**Title:** Voice conversations can become slow, unclear, silent, or incorrectly interrupted in production.

**User impact:** Callers may wait too long, misunderstand the agent, think the call has failed during silence, or have their speech cut off or ignored. These failures erode trust and may block support or account transactions.

**Affected path:** Caller audio -> LiveKit/SIP -> VAD and turn detection -> streaming STT -> agent and tools -> LLM -> streaming TTS -> caller audio.

**Current safeguards in this repository:** The agent enables interruptions, configures Silero VAD and turn detection, uses provider fallback adapters, records STT/LLM/TTS and turn-latency metrics, and supports escalation. These are implementation controls, not production proof; provider fallback behavior, realistic network conditions, SIP calls, and concurrent-call capacity still need end-to-end verification.

## Triage and severity

| Severity | Example | Initial response |
|---|---|---|
| SEV-1 | Calls broadly cannot connect or callers cannot hear any response; safety or account authorization may be bypassed | Declare incident, page on-call, stop risky writes if needed, route callers to human support, and preserve provider and service telemetry |
| SEV-2 | Major region/provider degradation, repeated long pauses, poor audio, or widespread interruption errors | Page voice-platform owner, enable the approved fallback or reduce traffic, and provide a callback/human option |
| SEV-3 | Isolated poor turns or a localized, recoverable quality regression | Capture the call/session identifiers, investigate the affected stage, and track corrective action |

Severity is based on caller impact and scope, not a single metric. Never put phone numbers, PINs, payment data, or raw sensitive transcripts into incident tickets or metric labels.

## Challenge register and handling plan

### 1. High latency

**Issue:** A long interval between caller speech and the first audible response breaks conversational flow.

**Signals to monitor**

- End-to-end turn latency: final transcript to first agent speech; break down STT finalization, tool calls, LLM time-to-first-token, and TTS time-to-first-audio.
- P50, P95, and P99 by channel, provider, region, and release. Compare to the proposed design goals of 800 ms P50 and 1.5 s P95; do not treat those goals as achieved until measured.
- Provider timeout/fallback counts, queue depth, active calls, and worker CPU/memory.

**Immediate response**

1. Confirm whether the delay is isolated to browser or SIP and identify the slowest stage from traces and provider dashboards.
2. Check provider health, rate limits, network path, worker saturation, and recent deployments.
3. If one provider is degraded, use only a tested fallback; otherwise reduce new-call admission or offer human transfer/callback.
4. Keep callers informed with a brief progress prompt when a tool or provider operation will take noticeable time. Do not repeat a write operation without checking its outcome.

**Prevention and follow-up**

- Maintain stage-level spans and histograms; keep high-cardinality and personal values out of labels.
- Load-test representative speech, barge-in, tool calls, and failure cases at expected concurrency.
- Tune endpointing, prompt/context size, retrieval top-k, provider regions, timeouts, and worker sizing from measured traces.
- Define alert thresholds from a healthy baseline and agreed SLO; alert on sustained tail latency and error-budget burn, not one slow call.

**Owner:** Voice platform on-call, with STT/LLM/TTS provider owners.

### 2. Poor voice quality

**Issue:** Distorted, clipped, robotic, mispronounced, or low-volume audio reduces comprehension and caller confidence.

**Signals to monitor**

- Provider audio errors, synthesis failures, reconnects, codec/sample-rate mismatch, packet loss, jitter, and WebRTC/SIP media quality.
- Human-reviewed quality scores from consented, access-controlled test calls; track pronunciation of plan names, prices, dates, and Indian PIN codes.
- Caller repeat requests, interruptions, early hangups, and escalation rates as indirect signals.

**Immediate response**

1. Determine whether the issue affects all calls or a specific channel, codec, voice, region, or provider.
2. Validate inbound and outbound sample rates/codecs and inspect media/network telemetry before changing model or voice settings.
3. Switch to a verified fallback voice/provider if the primary is degraded; shorten responses and offer a human if intelligibility remains poor.
4. Do not enable or distribute call recordings for diagnosis without documented consent, access controls, retention, and applicable privacy review.

**Prevention and follow-up**

- Keep a repeatable audio regression set covering supported devices, accents, names, prices, and noisy conditions.
- Validate voice and codec changes with human listening and objective media checks before rollout.
- Use staged deployment and a tested rollback path for provider, voice, and audio pipeline changes.
- Review transcripts only under approved privacy controls; redact PII and exclude authentication secrets.

**Owner:** Voice platform team and conversational UX/QA.

### 3. Silence and long pauses

**Issue:** A prolonged period without agent audio makes a live call feel disconnected even when processing continues.

**Signals to monitor**

- Time between final caller transcript and first agent audio, and gaps between generated audio segments.
- Calls with no first response, provider timeouts, silent audio frames, and callers disconnecting during processing.
- Separate intentional listening pauses from stalled tool/provider work.

**Immediate response**

1. Verify that the session and media connection are still active and determine whether STT, LLM, a tool, or TTS is blocked.
2. If processing is continuing, provide a short, truthful status message where safe; never imply that an account action completed before confirming its result.
3. On timeout or repeated failure, stop waiting, apologize briefly, and offer transfer or callback.
4. If audio transmission is broken, reconnect only through the supported path or route the caller to human support.

**Prevention and follow-up**

- Set explicit per-provider and per-tool deadlines, cancellation behavior, and bounded retries.
- Test silence detection separately from normal caller pauses, hold time, and noisy backgrounds.
- Add a watchdog for sessions that are connected but produce no audio/progress beyond a baseline-derived threshold.
- Ensure status prompts do not overlap caller speech and can be interrupted.

**Owner:** Agent runtime on-call.

### 4. Incorrect turn detection

**Issue:** The system decides the caller is done too early or fails to recognize the end of a turn. This can cut off speech, delay a response, or cause the agent and caller to talk over one another.

**Signals to monitor**

- False endpointing, repeated barge-in cancellation, agent speech overlapping caller speech, and long endpointing delays.
- Differences by channel, language/accent, noise level, VAD configuration, and release.
- User corrections such as “I wasn't finished” and callers repeating a complete utterance.

**Immediate response**

1. Confirm whether the failure is early endpointing, missed endpointing, or incorrect interruption handling.
2. Check VAD/turn-detector configuration and compare browser versus SIP audio framing and noise conditions.
3. Roll back the last detector/configuration change if incidents correlate with it.
4. If callers are repeatedly interrupted, reduce aggressive endpointing only through a tested configuration and provide a clear human fallback.

**Prevention and follow-up**

- Build a labeled test corpus with short pauses, long pauses, accents, disfluencies, background noise, and caller barge-in.
- Tune minimum/maximum endpointing and interruption thresholds using offline replay and staged live tests.
- Test that caller interruption cancels stale LLM/TTS output and that a new turn does not reuse an obsolete pending action.
- Treat explicit confirmation for account writes as separate from speech endpoint detection; ambiguous “yes” must not authorize a write.

**Owner:** Agent runtime and speech-quality engineering.

## Incident workflow

1. **Detect:** Alert on sustained user-impacting trends and provider availability; confirm with a synthetic call and current incident reports.
2. **Triage:** Assign incident commander and voice-platform lead, establish scope by channel/region/release, and record start time and caller impact.
3. **Mitigate:** Prefer a tested provider fallback, traffic reduction, rollback, or human/callback route. Disable a risky write capability if its completion state cannot be determined safely.
4. **Communicate:** Give support staff an approved caller message and keep status updates factual. Never expose internal stack traces or sensitive customer data.
5. **Recover:** Verify with synthetic and human-observed calls across the affected channel before restoring normal traffic.
6. **Review:** Within the team's incident-review window, document timeline, contributing factors, detection gaps, corrective actions, owners, and due dates. Avoid blame.

## Production readiness and rollout gates

Do not call the system production-ready until each gate has evidence and an accountable owner:

| Gate | Required evidence |
|---|---|
| Latency | End-to-end stage breakdown under realistic browser and PSTN/SIP traffic; agreed P50/P95/P99 SLO and alert policy |
| Voice quality | Regression suite and human listening review for each supported voice, codec, and representative caller conditions |
| Silence recovery | Tests for provider hangs, tool timeouts, dropped media, no-response watchdog, and human/callback fallback |
| Turn detection | Labeled replay and staged-call results for endpointing, barge-in, overlap, and speech resumption |
| Resilience | Provider outage, rate limit, timeout, cancellation, retry, and fallback exercises; no duplicate business writes |
| Privacy and security | Recording consent/retention policy, redaction checks, secret management, access review, and tested identity/write authorization |
| Capacity | Load test at expected concurrency with headroom; documented worker, LiveKit/SIP, provider, Chroma, and Redis capacity |
| Operations | On-call ownership, dashboards, alerts, runbooks, rollback steps, support communications, and incident review process |

The repository's Prometheus metrics include turn and stage latency, tool latency, active calls, provider errors, and guardrail events. Confirm that these are exported, scraped, and dashboarded in the target deployment before relying on them for alerts. Test synthetic calls without personal data and keep raw transcripts/recordings disabled unless an approved use case and privacy controls are in place.

## Follow-up issue checklist

Create one tracked work item per unresolved challenge after baseline testing:

- [ ] Latency: record baseline and target percentiles, slowest stages, owner, and mitigation.
- [ ] Voice quality: identify failing channel/provider/codec and attach privacy-safe test evidence.
- [ ] Silence: reproduce a stalled or silent path and verify timeout plus caller-facing recovery.
- [ ] Turn detection: reproduce early/late endpointing and verify interruption and confirmation behavior.
- [ ] Production gates: attach load, resilience, privacy, and rollback evidence before launch approval.

## Related documentation

- [Architecture](architecture.md) for runtime and deployment topology.
- [Operations](../observability/README.md) for metrics and dashboard setup.
- [Root README](../README.md) for local validation steps and known production limitations.
