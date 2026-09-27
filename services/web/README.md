# Browser voice client

`static/index.html` is a small LiveKit WebRTC client for manual end-to-end tests. `main.py` serves
the UI and issues room-scoped tokens from the server; LiveKit API credentials are never sent to the
browser.

## Run

Configure `.env` with `LIVEKIT_URL`, `LIVEKIT_API_KEY` and `LIVEKIT_API_SECRET`, start LiveKit and
the agent worker, then:

```powershell
uvicorn services.web.main:app --host 127.0.0.1 --port 8000
```

Open <http://localhost:8000>, allow microphone access and start the call. The endpoint
`POST /api/token` creates a random room and dispatches the configured agent. `/health` checks the
web API; `/docs` shows its OpenAPI schema.

## Browser behavior

- The client obtains the short-lived JWT from `/api/token`, connects to LiveKit and publishes a
  microphone track with echo cancellation, noise suppression and automatic gain control.
- Agent audio is attached as an audio element; LiveKit handles stream playback and barge-in.
- Transcription events are appended to the test transcript panel when published by the room.
- Ending the call disconnects the browser participant.

## Validation and troubleshooting

```powershell
python -c "from fastapi.testclient import TestClient; from services.web.main import app; c=TestClient(app); assert c.get('/health').status_code == 200; assert c.get('/').status_code == 200; print('web API OK')"
```

If token creation returns 503, set the LiveKit URL and API credentials. A 502 means room creation
or agent dispatch failed; inspect LiveKit service logs and confirm the agent name matches
`AGENT_DISPATCH_NAME`. Browser microphone access requires HTTPS or localhost. The static page uses
the `livekit-client` CDN; a production deployment should pin and bundle a reviewed frontend
dependency rather than use an unpinned CDN asset.

This local UI is a test tool, not an authenticated customer portal. Add origin restrictions,
authentication, abuse controls, CSRF protection and rate limits before exposing its token endpoint.

The optional Streamlit shell in the repository root (`streamlit run streamlit_app.py`) embeds this
same browser client. Set `VOICE_WEB_CLIENT_URL` to the browser-reachable URL of this service if it
is not available at `http://localhost:8000/`.
