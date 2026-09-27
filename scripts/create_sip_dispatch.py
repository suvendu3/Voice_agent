"""Create a LiveKit SIP dispatch rule for an already-configured inbound trunk.

Required env vars:
  LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET
  LIVEKIT_INBOUND_TRUNK_ID, LIVEKIT_INBOUND_NUMBERS (comma-separated E.164 numbers)
"""
from __future__ import annotations

import asyncio
import os

from livekit import api
from dotenv import load_dotenv

load_dotenv()


async def main() -> None:
    required = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET", "LIVEKIT_INBOUND_TRUNK_ID",
                "LIVEKIT_INBOUND_NUMBERS")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise SystemExit("Missing required environment variables: " + ", ".join(missing))
    numbers = [item.strip() for item in os.environ["LIVEKIT_INBOUND_NUMBERS"].split(",") if item.strip()]
    rule = api.SIPDispatchRule(
        dispatch_rule_individual=api.SIPDispatchRuleIndividual(room_prefix="pstn-", pin="")
    )
    request = api.CreateSIPDispatchRuleRequest(
        rule=rule,
        trunk_ids=[os.environ["LIVEKIT_INBOUND_TRUNK_ID"]],
        inbound_numbers=numbers,
        name="Nova Telecom support inbound",
        room_config=api.RoomConfiguration(
            agents=[api.RoomAgentDispatch(agent_name=os.getenv("AGENT_DISPATCH_NAME", "telecom-support"))]
        ),
    )
    async with api.LiveKitAPI(os.environ["LIVEKIT_URL"], os.environ["LIVEKIT_API_KEY"],
                              os.environ["LIVEKIT_API_SECRET"]) as lk:
        result = await lk.sip.create_dispatch_rule(request)
    print(f"Created dispatch rule {result.sip_dispatch_rule_id} for {len(numbers)} inbound number(s).")


if __name__ == "__main__":
    asyncio.run(main())
