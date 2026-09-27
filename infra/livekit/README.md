# Local LiveKit server

`livekit.yaml` configures the self-hosted LiveKit server for local browser tests. Docker Compose
mounts it read-only into the `livekit/livekit-server` container.

## Local settings

- Signalling/API: TCP 7880.
- WebRTC TCP fallback: 7881.
- Local UDP media range: 50000–50100.
- Development API key: `devkey`; development secret: `secret`.
- Redis is used for coordination.
- External-IP detection is disabled for local development.

Use matching `LIVEKIT_API_KEY`/`LIVEKIT_API_SECRET` and `LIVEKIT_URL` values in the worker and
web API. Browser clients need a browser-reachable URL (`ws://localhost:7880` locally); containers
use the Compose service hostname (`ws://livekit:7880`).

## Start and check

```powershell
docker compose up -d redis livekit
```

Inspect `docker compose logs livekit` if rooms fail to connect. Confirm host firewall rules permit
the WebRTC UDP range. For a remote/public server, configure the public IP, TLS, external TURN as
needed, and production-grade keys. Never expose the bundled development credentials.
