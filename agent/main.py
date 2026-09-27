"""LiveKit Agents worker entrypoint."""
from __future__ import annotations

import asyncio
import logging
import os

from livekit import agents
from livekit.agents import AgentServer, AgentSession, JobContext, inference, metrics as agent_metrics
from livekit.plugins import silero

from agent.backend import build_backend
from agent.config import SETTINGS
from agent.memory import build_memory
from agent.providers import build_llm, build_stt, build_tts
from agent.rag import build_retriever
from agent.state import CallState
from agent.support_agent import TelecomSupportAgent
from agent.telemetry import ACTIVE_CALLS, CALLS_TOTAL, STAGE_LATENCY, TURN_LATENCY, init_telemetry
from agent.tools import ToolExecutor

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(),
                    format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("agent.worker")

server = AgentServer(
    num_idle_processes=int(os.getenv("LIVEKIT_IDLE_PROCESSES", "1")),
)


@server.rtc_session(agent_name=SETTINGS.agent_dispatch_name)
async def entrypoint(ctx: JobContext) -> None:
    init_telemetry(metrics_port=SETTINGS.metrics_port)
    await ctx.connect()
    participant = await ctx.wait_for_participant()
    ACTIVE_CALLS.inc()
    channel = "sip" if any(p.identity.startswith("sip_") for p in ctx.room.remote_participants.values()) else "web"
    state = CallState(channel=channel)
    state.caller_phone = participant.attributes.get("sip.phoneNumber") or participant.attributes.get("phone_number")
    session: AgentSession = AgentSession(
        vad=silero.VAD.load(),
        stt=build_stt(),
        llm=build_llm(),
        tts=build_tts(),
        turn_detection=inference.TurnDetector(),
        allow_interruptions=True,
        min_endpointing_delay=0.25,
        max_endpointing_delay=1.0,
        false_interruption_timeout=1.0,
        preemptive_generation=True,
    )

    @session.on("metrics_collected")
    def on_metrics_collected(event) -> None:
        m = event.metrics
        if isinstance(m, agent_metrics.STTMetrics):
            STAGE_LATENCY.labels(stage="stt").observe(m.duration)
        elif isinstance(m, agent_metrics.LLMMetrics):
            STAGE_LATENCY.labels(stage="llm_ttft").observe(m.ttft or m.duration)
        elif isinstance(m, agent_metrics.TTSMetrics):
            STAGE_LATENCY.labels(stage="tts_ttfb").observe(m.ttfb)
        agent_metrics.log_metrics(m)

    turn_started_at: float | None = None

    @session.on("user_input_transcribed")
    def on_user_transcribed(event) -> None:
        nonlocal turn_started_at
        if event.is_final:
            turn_started_at = asyncio.get_running_loop().time()

    @session.on("agent_state_changed")
    def on_agent_state_changed(event) -> None:
        nonlocal turn_started_at
        if event.new_state == "speaking" and turn_started_at is not None:
            elapsed = asyncio.get_running_loop().time() - turn_started_at
            TURN_LATENCY.observe(elapsed)
            turn_started_at = None
    backend = build_backend()
    agent = TelecomSupportAgent(ToolExecutor(backend, build_retriever(), state), build_memory())
    outcome = "completed"
    try:
        await session.start(agent=agent, room=ctx.room)
        log.info("call connected", extra={"call_id": state.call_id, "channel": channel})
        disconnected = asyncio.get_running_loop().create_future()

        def on_disconnect(*_args) -> None:
            if not disconnected.done():
                disconnected.set_result(None)

        ctx.room.on("disconnected", on_disconnect)
        await disconnected
    except asyncio.CancelledError:
        outcome = "cancelled"
        raise
    except Exception:
        outcome = "error"
        log.exception("call failed", extra={"call_id": state.call_id})
        raise
    finally:
        ACTIVE_CALLS.dec()
        CALLS_TOTAL.labels(channel=channel, outcome=outcome).inc()
        if state.account_id:
            turns = [
                f"intent={intent}" for intent in state.intents
            ]
            if state.actions_log:
                turns.extend(f"tool={a['action']} status={a['result'].get('status')}"
                             for a in state.actions_log[-8:])
            await agent.memory.save(state.account_id, {
                "call_id": state.call_id,
                "summary": "; ".join(turns) or "Support call",
                "intents": state.intents,
                "outcome": outcome,
            })
        close = getattr(backend, "aclose", None)
        if close:
            await close()


if __name__ == "__main__":
    agents.cli.run_app(server)
