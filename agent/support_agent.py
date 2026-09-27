"""LiveKit Agent: wires tools, guardrails, state machine and memory into the voice pipeline."""
from __future__ import annotations

import asyncio
import logging
from typing import Annotated

from livekit.agents import Agent, RunContext, function_tool, get_job_context, llm
from pydantic import Field

from .guardrails import inspect_input, is_affirmative, redact
from .memory import LongTermMemory, summarize_history
from .prompts import GREETING, SYSTEM_PROMPT
from .state import CallState, Stage
from .telemetry import GUARDRAIL_EVENTS
from .tools import ToolExecutor

log = logging.getLogger("agent.support")


class TelecomSupportAgent(Agent):
    def __init__(self, executor: ToolExecutor, memory: LongTermMemory, *, greet: bool = True):
        super().__init__(instructions=SYSTEM_PROMPT)
        self.ex = executor
        self.memory = memory
        self._greet = greet

    @property
    def state(self) -> CallState:
        return self.ex.state

    async def on_enter(self) -> None:
        if self._greet:
            # say() streams a fixed greeting straight to TTS: no LLM round trip on pickup.
            self.session.say(GREETING, allow_interruptions=True)

    async def on_user_turn_completed(self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage) -> None:
        """Runs after STT final transcript, before the LLM. Deterministic guardrails live here."""
        text = new_message.text_content or ""
        st = self.state
        st.last_user_text = text
        # Write tools only execute if THIS caller utterance is a clear "yes" (checked in ToolExecutor).
        st.user_confirmed_turn = bool(st.pending) and is_affirmative(text)
        if st.pending and not st.user_confirmed_turn:
            st.pending = None

        v = inspect_input(text)
        st.frustration += v.frustration
        notes: list[str] = []
        if v.injection:
            GUARDRAIL_EVENTS.labels(kind="prompt_injection").inc()
        if v.topic == "blocked":
            GUARDRAIL_EVENTS.labels(kind="off_topic").inc()
        if v.wants_human:
            GUARDRAIL_EVENTS.labels(kind="human_requested").inc()
        if st.frustration >= self.ex_settings_threshold():
            GUARDRAIL_EVENTS.labels(kind="frustration").inc()
            notes.append("ESCALATION: the caller sounds frustrated. Empathise in one sentence and call "
                         "transfer_to_human.")
        if note := v.system_note():
            notes.append(note)
        notes.append(f"CALL CONTEXT: {st.context_note()}")
        turn_ctx.add_message(role="system", content="[SYSTEM NOTE] " + "\n".join(notes))

    @staticmethod
    def ex_settings_threshold() -> int:
        from .config import SETTINGS
        return SETTINGS.frustration_threshold

    # ------------------------------------------------------------------ tools
    @function_tool()
    async def lookup_caller(
        self, context: RunContext,
        phone: Annotated[str | None, Field(description="Caller's mobile number if they stated it. Omit to use "
                                                        "caller ID.")] = None,
    ) -> dict:
        """Look up the caller's customer account (get_customer). Call before verification."""
        return await self.ex.lookup_caller(phone)

    @function_tool()
    async def verify_identity(self, context: RunContext,
                              pin: Annotated[str, Field(description="The 4-digit account PIN")]) -> dict:
        """Verify the caller with their 4-digit account PIN."""
        res = await self.ex.verify_identity(pin)
        if res.get("status") == "verified" and self.state.account_id:
            hist = await self.memory.load(self.state.account_id)
            self.state.history_summary = summarize_history(hist)
            if self.state.history_summary:
                res["previous_interactions"] = self.state.history_summary
        return res

    @function_tool()
    async def get_plans(self, context: RunContext) -> dict:
        """List all available mobile plans with price, data, validity, 5G and roaming benefits."""
        return await self.ex.get_plans()

    @function_tool()
    async def check_coverage(self, context: RunContext,
                             pincode: Annotated[str, Field(description="6-digit Indian PIN code")]) -> dict:
        """Check 4G/5G network coverage and any outages for a PIN code."""
        return await self.ex.check_coverage(pincode)

    @function_tool()
    async def get_usage(self, context: RunContext) -> dict:
        """Get the verified caller's data, voice and SMS usage for the current cycle."""
        return await self.ex.get_usage()

    @function_tool()
    async def get_account_summary(self, context: RunContext) -> dict:
        """Get the verified caller's current plan, account status and balance due."""
        return await self.ex.get_account_summary()

    @function_tool()
    async def search_knowledge_base(self, context: RunContext,
                                    query: Annotated[str, Field(description="Self-contained search query")]) -> dict:
        """Search policy docs about plans, roaming, billing, coverage, outages, technician visits."""
        return await self.ex.search_knowledge_base(query)

    @function_tool()
    async def get_available_slots(
        self, context: RunContext,
        kind: Annotated[str, Field(description="'callback' or 'technician'")] = "callback",
    ) -> dict:
        """Get available callback or technician appointment slots (ISO-8601 Asia/Kolkata time)."""
        return await self.ex.get_available_slots(kind)

    @function_tool()
    async def change_plan(self, context: RunContext,
                          plan_id: Annotated[str, Field(description="Target plan id, e.g. MAX-599")],
                          confirmed: Annotated[bool, Field(description="True only after caller said yes")] = False,
                          ) -> dict:
        """Change the caller's plan. Two-phase: first call returns a summary to confirm."""
        return await self.ex.change_plan(plan_id, confirmed)

    @function_tool()
    async def book_appointment(self, context: RunContext,
                               slot: Annotated[str, Field(description="Exact slot from get_available_slots")],
                               kind: Annotated[str, Field(description="'callback' or 'technician'")] = "callback",
                               notes: Annotated[str, Field(description="Short reason")] = "",
                               confirmed: bool = False) -> dict:
        """Book a callback or technician appointment. Two-phase confirmation."""
        return await self.ex.book_appointment(slot, kind, notes, confirmed)

    @function_tool()
    async def create_payment_link(self, context: RunContext,
                                  amount_inr: Annotated[float | None, Field(
                                      description="Amount in INR; omit to use balance due")] = None,
                                  confirmed: bool = False) -> dict:
        """Send a secure payment link by SMS. Two-phase confirmation. Never collect card details."""
        return await self.ex.create_payment_link(amount_inr, confirmed)

    @function_tool()
    async def create_ticket(self, context: RunContext,
                            category: Annotated[str, Field(description="network|billing|plan|device|privacy|other")],
                            summary: Annotated[str, Field(description="One-line issue summary")],
                            priority: str = "normal", confirmed: bool = False) -> dict:
        """Create a support ticket. First call asks permission; confirm only after the caller says yes."""
        return await self.ex.create_ticket(category, summary, priority, confirmed)

    @function_tool()
    async def transfer_to_human(self, context: RunContext,
                                reason: Annotated[str, Field(description="Why the caller is being transferred")]
                                ) -> dict:
        """Hand the call to a human support executive."""
        res = await self.ex.transfer_to_human(reason)
        target = res.get("sip_transfer_to")
        asyncio.create_task(self._do_transfer(context, target))
        return res

    @function_tool()
    async def end_call(self, context: RunContext) -> dict:
        """End the call after saying goodbye and when the caller has nothing else."""
        self.state.try_transition(Stage.WRAP_UP)
        self.state.try_transition(Stage.ENDED)
        asyncio.create_task(self._hangup(context))
        return {"status": "ending"}

    # ------------------------------------------------------------------ call control
    async def _do_transfer(self, context: RunContext, target: str | None) -> None:
        try:
            await context.wait_for_playout()
        except Exception:
            pass
        try:
            job = get_job_context()
        except RuntimeError:
            return  # text-mode / tests
        sip_identity = next((p.identity for p in job.room.remote_participants.values()
                             if p.kind == 3 or p.identity.startswith("sip_")), None)  # 3 = SIP
        if sip_identity and target:
            try:
                await job.transfer_sip_participant(sip_identity, target)
                log.info("SIP transfer -> %s", redact(target))
            except Exception as e:
                log.error("SIP transfer failed: %s", e)
        else:
            log.info("web session: transfer simulated (queue handoff)")

    async def _hangup(self, context: RunContext) -> None:
        try:
            await context.wait_for_playout()
            await asyncio.sleep(0.5)
            get_job_context().shutdown(reason="agent_end_call")
        except RuntimeError:
            pass
