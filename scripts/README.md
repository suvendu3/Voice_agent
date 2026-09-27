# Scripts

## Local latency benchmark

`latency_benchmark.py` measures the local in-process business-tool plus BM25 retrieval path:

```powershell
python scripts/latency_benchmark.py --iterations 200
```

It reports P50/P95/mean. It deliberately excludes microphone, VAD, streaming STT, model inference,
TTS, LiveKit network, carrier and Chroma warm-up; it is not proof of the end-to-end SLO.

## SIP dispatch rule

`create_sip_dispatch.py` creates a LiveKit SIP dispatch rule for an existing inbound trunk. It
requires `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_INBOUND_TRUNK_ID` and
`LIVEKIT_INBOUND_NUMBERS` (comma-separated E.164 numbers). Load a protected local `.env`, then:

```powershell
python scripts/create_sip_dispatch.py
```

This script creates a cloud resource. Confirm the target LiveKit project, trunk ID and numbers
before running; never print or commit secrets.
