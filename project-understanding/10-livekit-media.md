# 10 — LiveKit media server

## Role

LiveKit terminates WebRTC/SIP room media and routes caller tracks to the Python agent. It provides
real-time audio transport; VAD, endpointing, agent turn policy and speech provider setup are in the
worker.

## Local settings

`infra/livekit/livekit.yaml` is mounted read-only by Compose:

- signalling/API: 7880
- WebRTC TCP fallback: 7881
- local UDP media range: 50000–50100
- Redis coordination
- development key `devkey`, secret `secret`

Use the same API credentials for worker and web API. Containers use `ws://livekit:7880`; the local
browser uses a host address such as `ws://localhost:7880`.

## Run and validate

```powershell
docker compose up -d redis livekit
docker compose logs livekit
```

Check that the browser can obtain a token, join a room and publish/receive audio. If signalling works
but media does not, check host firewall/NAT and UDP range.

## Production

Development key material and disabled external-IP behavior are not production configuration.
Use TLS/public endpoint, secure credentials, public IP/ICE/TURN strategy, firewall rules and
capacity/redundancy appropriate to the carrier region. Do not expose development ports and keys.
See [source guide](../infra/livekit/README.md).
