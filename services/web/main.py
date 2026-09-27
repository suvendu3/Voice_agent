"""Local browser-client API. Never expose LiveKit API secrets to the browser."""
from __future__ import annotations

import os
import re
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from livekit import api
from pydantic import BaseModel

from agent.config import SETTINGS

app = FastAPI(title="Telecom Voice Agent Browser Client")
WEB_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


class TokenRequest(BaseModel):
    room: str | None = None
    name: str = "Web caller"


@app.get("/")
async def home():
    return FileResponse(os.path.join(WEB_DIR, "index.html"))


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/token")
async def token(body: TokenRequest):
    url = os.getenv("LIVEKIT_URL", "")
    key = os.getenv("LIVEKIT_API_KEY", "")
    secret = os.getenv("LIVEKIT_API_SECRET", "")
    if not url or not key or not secret:
        raise HTTPException(503, "LiveKit is not configured")
    room = body.room or f"voice-{uuid.uuid4().hex[:12]}"
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", room):
        raise HTTPException(422, "invalid room name")
    token = (api.AccessToken(key, secret)
             .with_identity(f"web-{uuid.uuid4().hex[:8]}")
             .with_name(body.name[:80])
             .with_grants(api.VideoGrants(room_join=True, room=room, can_publish=True,
                                          can_subscribe=True, can_publish_data=True))
             .to_jwt())
    try:
        async with api.LiveKitAPI(url, key, secret) as lk:
            await lk.room.create_room(api.CreateRoomRequest(name=room, empty_timeout=300))
            await lk.agent_dispatch.create_dispatch(
                api.CreateAgentDispatchRequest(agent_name=SETTINGS.agent_dispatch_name, room=room)
            )
    except Exception as exc:
        raise HTTPException(502, "Could not create a LiveKit room or dispatch the agent") from exc
    return {"serverUrl": url, "participantToken": token, "room": room}
