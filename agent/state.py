"""Conversation state machine + short-term (session) memory."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Stage(str, Enum):
    GREETING = "greeting"
    VERIFICATION = "verification"
    INTENT = "intent"
    RESOLUTION = "resolution"
    WRAP_UP = "wrap_up"
    TRANSFERRED = "transferred"
    ENDED = "ended"


_ALLOWED: dict[Stage, set[Stage]] = {
    Stage.GREETING: {Stage.VERIFICATION, Stage.INTENT, Stage.TRANSFERRED, Stage.ENDED},
    Stage.VERIFICATION: {Stage.INTENT, Stage.RESOLUTION, Stage.TRANSFERRED, Stage.WRAP_UP, Stage.ENDED},
    Stage.INTENT: {Stage.VERIFICATION, Stage.RESOLUTION, Stage.WRAP_UP, Stage.TRANSFERRED, Stage.ENDED},
    Stage.RESOLUTION: {Stage.VERIFICATION, Stage.INTENT, Stage.RESOLUTION, Stage.WRAP_UP,
                       Stage.TRANSFERRED, Stage.ENDED},
    Stage.WRAP_UP: {Stage.INTENT, Stage.RESOLUTION, Stage.TRANSFERRED, Stage.ENDED},
    Stage.TRANSFERRED: {Stage.ENDED},
    Stage.ENDED: set(),
}


@dataclass
class PendingAction:
    kind: str  # change_plan | book_appointment | payment_link
    params: dict[str, Any]
    summary: str
    token: str = field(default_factory=lambda: uuid.uuid4().hex[:6])
    created_at: float = field(default_factory=time.time)
    ttl_s: float = 180

    def expired(self) -> bool:
        return time.time() - self.created_at > self.ttl_s


@dataclass
class CallState:
    call_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    caller_phone: str | None = None
    channel: str = "web"  # web | sip
    language: str = "en"
    stage: Stage = Stage.GREETING
    customer: dict[str, Any] | None = None
    verified: bool = False
    failed_verifications: int = 0
    intents: list[str] = field(default_factory=list)
    pending: PendingAction | None = None
    last_user_text: str = ""
    user_confirmed_turn: bool = False
    frustration: int = 0
    low_confidence_turns: int = 0
    actions_log: list[dict[str, Any]] = field(default_factory=list)
    history_summary: str | None = None
    transitions: list[tuple[str, str, float]] = field(default_factory=list)

    @property
    def account_id(self) -> str | None:
        return self.customer["account_id"] if self.customer else None

    def transition(self, to: Stage) -> None:
        if to == self.stage:
            return
        if to not in _ALLOWED[self.stage]:
            raise ValueError(f"illegal transition {self.stage.value} -> {to.value}")
        self.transitions.append((self.stage.value, to.value, time.time()))
        self.stage = to

    def try_transition(self, to: Stage) -> bool:
        try:
            self.transition(to)
            return True
        except ValueError:
            return False

    def record(self, action: str, result: dict[str, Any] | None = None) -> None:
        self.actions_log.append({"action": action, "at": time.time(), "result": result or {}})

    def context_note(self) -> str:
        parts = [f"stage={self.stage.value}", f"verified={self.verified}"]
        if self.customer:
            parts.append(f"customer_first_name={self.customer['name'].split()[0]}")
            parts.append(f"current_plan={self.customer.get('plan_id')}")
            parts.append(f"account_status={self.customer.get('status')}")
            parts.append(f"balance_due_inr={self.customer.get('balance_due_inr')}")
        if self.pending and not self.pending.expired():
            parts.append(f"awaiting_confirmation_for=\"{self.pending.summary}\"")
        if self.history_summary:
            parts.append(f"previous_interactions=\"{self.history_summary}\"")
        return "; ".join(parts)
