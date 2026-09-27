# 06 — Browser voice test client and Streamlit shell

## Purpose

`services/web/static/index.html` is a lightweight manual voice test page using the LiveKit browser
SDK. `services/web/main.py` serves that page and creates a LiveKit room, scoped JWT and agent
dispatch. Provider/API secrets never go to JavaScript.

The root `streamlit_app.py` is a Streamlit presentation shell around this same browser client. It
does not implement a second audio pipeline: the embedded page still requests its scoped token from
the FastAPI service and sends/receives audio directly through LiveKit.

## Browser flow

1. Browser requests `POST /api/token` with a display name.
2. Server validates LiveKit environment settings, creates a fresh random room, creates an
   identity-scoped token with only room join/publish/subscribe grants, and dispatches the agent.
3. Browser connects to LiveKit and publishes the microphone track with echo cancellation,
   noise suppression and automatic gain control.
4. Remote audio is played by the page; transcript events are shown when available.
5. End Call disconnects the browser participant.

## Run and validate

Start LiveKit and the worker with valid credentials, then:

```powershell
uvicorn services.web.main:app --host 127.0.0.1 --port 8000
```

Visit <http://localhost:8000>. Browser microphone permissions work on localhost or HTTPS.
`GET /health` checks the API; `GET /docs` shows OpenAPI. Run
`python -m pytest -q tests/test_services.py` for a static-page/API smoke test.

With the web service and agent running, launch the optional Streamlit shell using
`streamlit run streamlit_app.py` and visit <http://localhost:8501>. Set `VOICE_WEB_CLIENT_URL` to
the browser-reachable web-service URL if it is not `http://localhost:8000/`.

## Production caveats

The page imports `livekit-client` from a CDN; pin and bundle a reviewed version in production.
Before public exposure, add user authentication, allowed-origin/CORS policy, CSRF/abuse protections,
rate limits, token issuance controls and access logs that do not contain caller secrets. See the
[service guide](../services/web/README.md).
