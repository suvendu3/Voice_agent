"""Framework-agnostic business tool implementations.

`ToolExecutor` owns all guardrail enforcement that must NOT depend on the LLM behaving:
  * identity verification before any account access
  * two-phase commit for writes: 1st call -> pending action + "ask to confirm";
    2nd call with confirmed=True only succeeds if the caller's latest utterance was affirmative
  * PII masking in results returned to the LLM
The LiveKit function_tool wrappers (agent/tools/livekit_tools.py) are thin adapters around this.
"""
from __future__ import annotations

import logging
import re
import time
from typing import Any

from ..backend import BackendError, TelecomBackend
from ..config import SETTINGS
from ..guardrails import mask_phone
from ..rag import Retriever, format_context
from ..state import CallState, PendingAction, Stage
from ..telemetry import TOOL_CALLS, TOOL_LATENCY, tracer

log = logging.getLogger("agent.tools")

NEEDS_VERIFICATION = {"status": "error", "error": "not_verified",
                      "instruction": "Ask the caller for their 4-digit account PIN and call verify_identity."}


def _err(code: str, instruction: str = "") -> dict[str, Any]:
    return {"status": "error", "error": code, "instruction": instruction or
            "Apologise briefly and offer to create a ticket or transfer to a human."}


class ToolExecutor:
    def __init__(self, backend: TelecomBackend, retriever: Retriever, state: CallState):
        self.backend, self.retriever, self.state = backend, retriever, state

    async def _run(self, name: str, coro):
        t0 = time.perf_counter()
        status = "ok"
        with tracer.start_as_current_span(f"tool.{name}") as span:
            span.set_attribute("call.id", self.state.call_id)
            try:
                res = await coro
                if isinstance(res, dict) and res.get("status") == "error":
                    status = res.get("error", "error")
                return res
            except BackendError as e:
                status = e.code
                log.warning("tool %s backend error: %s", name, e.code)
                if e.code == "upstream_unavailable":
                    return _err("service_unavailable",
                                "The system is temporarily unavailable. Apologise and offer a callback or ticket.")
                return _err(e.code)
            finally:
                dt = time.perf_counter() - t0
                span.set_attribute("tool.status", status)
                TOOL_CALLS.labels(tool=name, status=status).inc()
                TOOL_LATENCY.labels(tool=name).observe(dt)
                self.state.record(name, {"status": status, "ms": round(dt * 1000)})

    # ---------------- identity ----------------
    async def lookup_caller(self, phone: str | None = None) -> dict[str, Any]:
        async def go():
            ph = phone or self.state.caller_phone
            if not ph:
                return _err("no_phone", "Ask the caller for their registered 10-digit mobile number.")
            c = await self.backend.get_customer(ph)
            if not c:
                return _err("customer_not_found",
                            "Tell the caller no account was found for that number and ask them to re-check it, "
                            "or offer general help that doesn't need an account.")
            self.state.caller_phone = c["phone"]
            self.state.customer = c
            self.state.try_transition(Stage.VERIFICATION)
            return {"status": "found", "first_name": c["name"].split()[0], "phone": mask_phone(c["phone"]),
                    "instruction": "Greet the caller by first name and ask for their 4-digit account PIN."}
        return await self._run("get_customer", go())

    async def verify_identity(self, pin: str) -> dict[str, Any]:
        async def go():
            if self.state.verified:
                return {"status": "already_verified"}
            if not self.state.customer:
                return _err("no_customer", "Call lookup_caller first.")
            if self.state.failed_verifications >= SETTINGS.max_failed_verifications:
                return _err("locked", "Verification is locked. Call transfer_to_human.")
            pin_digits = re.sub(r"\D", "", pin)
            ok = len(pin_digits) == 4 and await self.backend.verify_pin(self.state.customer["phone"], pin_digits)
            if not ok:
                self.state.failed_verifications += 1
                left = SETTINGS.max_failed_verifications - self.state.failed_verifications
                if left <= 0:
                    return _err("locked", "Too many failed attempts. Apologise and call transfer_to_human.")
                return {"status": "failed", "attempts_left": left,
                        "instruction": "Say the PIN did not match and ask them to try again."}
            self.state.verified = True
            self.state.try_transition(Stage.INTENT)
            c = self.state.customer
            return {"status": "verified", "name": c["name"], "plan_id": c["plan_id"],
                    "account_status": c["status"], "balance_due_inr": c["balance_due_inr"]}
        return await self._run("verify_identity", go())

    # ---------------- read tools ----------------
    async def get_plans(self) -> dict[str, Any]:
        async def go():
            plans = await self.backend.get_plans()
            return {"status": "ok", "plans": plans}
        return await self._run("get_plans", go())

    async def check_coverage(self, pincode: str) -> dict[str, Any]:
        async def go():
            pc = re.sub(r"\D", "", pincode)
            if len(pc) != 6:
                return _err("invalid_pincode", "Ask the caller for a valid 6-digit PIN code.")
            self.state.try_transition(Stage.RESOLUTION)
            return {"status": "ok", **await self.backend.check_coverage(pc)}
        return await self._run("check_coverage", go())

    async def get_usage(self) -> dict[str, Any]:
        async def go():
            if not self.state.verified:
                return NEEDS_VERIFICATION
            self.state.try_transition(Stage.RESOLUTION)
            return {"status": "ok", **await self.backend.get_usage(self.state.account_id)}
        return await self._run("get_usage", go())

    async def get_account_summary(self) -> dict[str, Any]:
        async def go():
            if not self.state.verified:
                return NEEDS_VERIFICATION
            c = self.state.customer
            return {"status": "ok", "plan_id": c["plan_id"], "account_status": c["status"],
                    "balance_due_inr": c["balance_due_inr"], "pincode": c.get("pincode")}
        return await self._run("get_account_summary", go())

    async def search_knowledge_base(self, query: str) -> dict[str, Any]:
        async def go():
            chunks = await self.retriever.search(query, SETTINGS.rag_top_k)
            return {"status": "ok", "context": format_context(chunks),
                    "instruction": "Answer ONLY from this context. If it says NO_RELEVANT_DOCUMENTS or doesn't "
                                   "contain the answer, say you're not sure and offer a human."}
        return await self._run("search_knowledge_base", go())

    async def get_available_slots(self, kind: str = "callback") -> dict[str, Any]:
        async def go():
            if kind not in ("callback", "technician"):
                return _err("invalid_kind", "kind must be callback or technician")
            return {"status": "ok", "kind": kind, "slots": (await self.backend.get_slots(kind))[:4]}
        return await self._run("get_available_slots", go())

    # ---------------- write tools (two-phase confirmation) ----------------
    def _confirm_gate(self, kind: str, params: dict[str, Any], summary: str,
                      confirmed: bool) -> dict[str, Any] | None:
        """Return a response if the action must NOT execute yet; None when cleared to execute."""
        p = self.state.pending
        matches = p is not None and p.kind == kind and p.params == params and not p.expired()
        if confirmed and matches and self.state.user_confirmed_turn:
            return None
        self.state.pending = PendingAction(kind, params, summary)
        return {"status": "confirmation_required", "summary": summary,
                "instruction": f"Read this back and ask the caller to explicitly confirm: '{summary}'. "
                               f"Only after they say yes, call this tool again with the same arguments "
                               f"and confirmed=true."}

    async def change_plan(self, plan_id: str, confirmed: bool = False) -> dict[str, Any]:
        async def go():
            if not self.state.verified:
                return NEEDS_VERIFICATION
            plans = {p["plan_id"]: p for p in await self.backend.get_plans()}
            pid = plan_id.strip().upper()
            if pid not in plans:
                return _err("invalid_plan", f"Valid plan ids: {', '.join(plans)}")
            if pid == self.state.customer["plan_id"]:
                return _err("same_plan", "Tell the caller they are already on this plan.")
            p = plans[pid]
            old_plan = plans[self.state.customer["plan_id"]]
            effective = "immediately" if p["price_inr"] > old_plan["price_inr"] else "at the next renewal"
            summary = (f"Change plan from {old_plan['name']} to {p['name']} at INR {p['price_inr']}, "
                       f"effective {effective}")
            gate = self._confirm_gate("change_plan", {"plan_id": pid}, summary, confirmed)
            if gate:
                return gate
            self.state.pending = None
            res = await self.backend.change_plan(self.state.account_id, pid)
            if res.get("effective") == "immediately":
                self.state.customer["plan_id"] = pid
            self.state.try_transition(Stage.RESOLUTION)
            return {"status": "done", **res}
        return await self._run("change_plan", go())

    async def book_appointment(self, slot: str, kind: str = "callback", notes: str = "",
                               confirmed: bool = False) -> dict[str, Any]:
        async def go():
            if not self.state.verified:
                return NEEDS_VERIFICATION
            if kind not in ("callback", "technician"):
                return _err("invalid_kind", "kind must be callback or technician")
            slots = await self.backend.get_slots(kind)
            if slot not in slots:
                return {"status": "error", "error": "slot_unavailable", "available_slots": slots[:4],
                        "instruction": "Offer these available slots instead."}
            summary = f"Book a {kind} on {slot}"
            gate = self._confirm_gate("book_appointment", {"slot": slot, "kind": kind}, summary, confirmed)
            if gate:
                return gate
            self.state.pending = None
            res = await self.backend.book_appointment(self.state.account_id, slot, kind, notes[:200])
            return {**res, "appointment_status": res.get("status"), "status": "done"}
        return await self._run("book_appointment", go())

    async def create_payment_link(self, amount_inr: float | None = None,
                                  confirmed: bool = False) -> dict[str, Any]:
        async def go():
            if not self.state.verified:
                return NEEDS_VERIFICATION
            amt = float(amount_inr) if amount_inr else float(self.state.customer.get("balance_due_inr") or 0)
            if amt <= 0:
                return _err("nothing_due", "Tell the caller there is no outstanding balance; ask for the amount "
                                           "if they want to pay in advance.")
            summary = (f"Send a secure payment link for INR {amt:.0f} by SMS to the number ending "
                       f"{mask_phone(self.state.customer['phone'])[-4:]}")
            gate = self._confirm_gate("payment_link", {"amount_inr": round(amt, 2)}, summary, confirmed)
            if gate:
                return gate
            self.state.pending = None
            res = await self.backend.create_payment_link(self.state.account_id, amt)
            return {"status": "done", "payment_id": res["payment_id"], "amount_inr": res["amount_inr"],
                    "delivery": "SMS", "expires_in_minutes": res["expires_in_minutes"]}
        return await self._run("create_payment_link", go())

    async def create_ticket(self, category: str, summary: str, priority: str = "normal",
                            confirmed: bool = False) -> dict[str, Any]:
        async def go():
            from ..guardrails import redact
            if self.state.customer and not self.state.verified:
                return NEEDS_VERIFICATION
            safe_summary = redact(summary)[:500]
            params = {"category": category[:40], "summary": safe_summary,
                      "priority": priority if priority in ("low", "normal", "high") else "normal"}
            gate = self._confirm_gate("create_ticket", params, f"Create a {params['priority']} priority "
                                      f"{params['category']} support ticket", confirmed)
            if gate:
                return gate
            self.state.pending = None
            res = await self.backend.create_ticket(self.state.account_id, params["category"],
                                                   params["summary"], params["priority"])
            return {"status": "done", "ticket_id": res["ticket_id"]}
        return await self._run("create_ticket", go())

    async def transfer_to_human(self, reason: str) -> dict[str, Any]:
        async def go():
            res = await self.backend.transfer_to_human(self.state.account_id, reason[:200])
            self.state.try_transition(Stage.TRANSFERRED)
            return {"status": "transferring", "queue": res["queue"],
                    "estimated_wait_seconds": res["estimated_wait_seconds"],
                    "sip_transfer_to": res.get("sip_transfer_to"),
                    "instruction": "Tell the caller you're connecting them to a specialist now."}
        return await self._run("transfer_to_human", go())
