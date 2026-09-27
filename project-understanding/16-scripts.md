# 16 — Utility scripts

## Latency benchmark

`scripts/latency_benchmark.py` measures in-process mock tool plus BM25 retrieval time:

```powershell
python scripts/latency_benchmark.py --iterations 200
```

It reports P50, P95 and mean. It excludes microphone, VAD, STT, cloud LLM, TTS, LiveKit transport,
carrier network and Chroma cold-start, so results are not the voice SLO.

## SIP dispatch creator

`scripts/create_sip_dispatch.py` creates a LiveKit SIP dispatch rule against an existing trunk.
Set `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_INBOUND_TRUNK_ID` and
`LIVEKIT_INBOUND_NUMBERS` in a protected environment, then run:

```powershell
python scripts/create_sip_dispatch.py
```

This changes a remote LiveKit project: verify project credentials, trunk and number before running.
See [scripts guide](../scripts/README.md).
