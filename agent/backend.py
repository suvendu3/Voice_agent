"""Business backend interface + implementations.

`TelecomBackend` is the seam: the mock HTTP service today, the real CRM / billing / calendar /
payment gateway tomorrow. Every call has a timeout and bounded retries with backoff.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Protocol, runtime_checkable

import httpx

from .config import SETTINGS

log = logging.getLogger("agent.backend")


class BackendError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


@runtime_checkable
class TelecomBackend(Protocol):
    async def get_customer(self, phone: str) -> dict[str, Any] | None: ...
    async def verify_pin(self, phone: str, pin: str) -> bool: ...
    async def get_plans(self) -> list[dict[str, Any]]: ...
    async def check_coverage(self, pincode: str) -> dict[str, Any]: ...
    async def get_usage(self, account_id: str) -> dict[str, Any]: ...
    async def change_plan(self, account_id: str, plan_id: str) -> dict[str, Any]: ...
    async def get_slots(self, kind: str) -> list[str]: ...
    async def book_appointment(self, account_id: str, slot: str, kind: str, notes: str) -> dict[str, Any]: ...
    async def create_payment_link(self, account_id: str, amount_inr: float) -> dict[str, Any]: ...
    async def create_ticket(self, account_id: str | None, category: str, summary: str,
                            priority: str) -> dict[str, Any]: ...
    async def transfer_to_human(self, account_id: str | None, reason: str) -> dict[str, Any]: ...


class HttpBackend:
    """Talks to services/mock_crm (or any API-compatible real service)."""

    def __init__(self, base_url: str | None = None, api_key: str | None = None,
                 timeout_s: float | None = None, retries: int = 2,
                 transport: httpx.AsyncBaseTransport | None = None):
        self._client = httpx.AsyncClient(
            base_url=base_url or SETTINGS.mock_crm_url,
            headers={"x-api-key": api_key or SETTINGS.mock_crm_api_key},
            timeout=timeout_s or SETTINGS.tool_timeout_s,
            transport=transport,
        )
        self._retries = retries

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _req(self, method: str, path: str, *, allow_404: bool = False, idempotent: bool = True,
                   **kw) -> Any:
        attempts = self._retries + 1 if idempotent else 1
        last: Exception | None = None
        for i in range(attempts):
            try:
                r = await self._client.request(method, path, **kw)
                if r.status_code == 404 and allow_404:
                    return None
                if r.status_code >= 500:
                    raise BackendError("upstream_unavailable", r.text)
                if r.status_code >= 400:
                    detail = r.json().get("detail", r.text) if r.headers.get("content-type", "").startswith(
                        "application/json") else r.text
                    raise BackendError(str(detail))
                return r.json()
            except (httpx.TransportError, BackendError) as e:
                if isinstance(e, BackendError) and e.code != "upstream_unavailable":
                    raise
                last = e
                log.warning("backend %s %s failed (attempt %d/%d): %s", method, path, i + 1, attempts, e)
                if i + 1 < attempts:
                    await asyncio.sleep(0.15 * (2 ** i))
        raise BackendError("upstream_unavailable", str(last))

    async def get_customer(self, phone):
        return await self._req("GET", f"/customers/{phone}", allow_404=True)

    async def verify_pin(self, phone, pin):
        return (await self._req("POST", "/customers/verify", json={"phone": phone, "pin": pin}))["verified"]

    async def get_plans(self):
        return await self._req("GET", "/plans")

    async def check_coverage(self, pincode):
        return await self._req("GET", f"/coverage/{pincode}")

    async def get_usage(self, account_id):
        return await self._req("GET", f"/accounts/{account_id}/usage")

    async def change_plan(self, account_id, plan_id):
        # Non-idempotent write: never blindly retry.
        return await self._req("POST", f"/accounts/{account_id}/plan", json={"plan_id": plan_id},
                               idempotent=False)

    async def get_slots(self, kind):
        return (await self._req("GET", "/appointments/slots", params={"kind": kind}))["slots"]

    async def book_appointment(self, account_id, slot, kind, notes):
        return await self._req("POST", "/appointments", idempotent=False,
                               json={"account_id": account_id, "slot": slot, "kind": kind, "notes": notes})

    async def create_payment_link(self, account_id, amount_inr):
        return await self._req("POST", "/payments/links", idempotent=False,
                               json={"account_id": account_id, "amount_inr": amount_inr})

    async def create_ticket(self, account_id, category, summary, priority):
        return await self._req("POST", "/tickets", idempotent=False, json={
            "account_id": account_id, "category": category, "summary": summary, "priority": priority})

    async def transfer_to_human(self, account_id, reason):
        return await self._req("POST", "/contact-center/transfer",
                               json={"account_id": account_id, "reason": reason})


class InProcessBackend:
    """Uses the mock store directly — for unit tests and offline text simulation."""

    def __init__(self, store=None):
        from services.mock_crm.store import COVERAGE, PLANS, STORE
        self.store = store or STORE
        self._plans, self._coverage = PLANS, COVERAGE

    async def get_customer(self, phone):
        return self.store.get_customer(phone)

    async def verify_pin(self, phone, pin):
        return self.store.verify_pin(phone, pin)

    async def get_plans(self):
        return list(self._plans.values())

    async def check_coverage(self, pincode):
        cov = self._coverage.get(pincode)
        if not cov:
            return {"pincode": pincode, "known": False, "4g": "unknown", "5g": "unknown", "outage": None}
        return {"pincode": pincode, "known": True, **cov}

    async def get_usage(self, account_id):
        u = self.store.get_usage(account_id)
        if not u:
            raise BackendError("account_not_found")
        return u

    async def change_plan(self, account_id, plan_id):
        try:
            return self.store.change_plan(account_id, plan_id)
        except KeyError:
            raise BackendError("account_not_found")
        except ValueError:
            raise BackendError("invalid_plan")

    async def get_slots(self, kind):
        return self.store.available_slots(kind)

    async def book_appointment(self, account_id, slot, kind, notes):
        try:
            return self.store.book_appointment(account_id, slot, kind, notes)
        except ValueError:
            raise BackendError("slot_taken")

    async def create_payment_link(self, account_id, amount_inr):
        try:
            return self.store.create_payment_link(account_id, amount_inr)
        except ValueError:
            raise BackendError("invalid_amount")

    async def create_ticket(self, account_id, category, summary, priority):
        return self.store.create_ticket(account_id, category, summary, priority)

    async def transfer_to_human(self, account_id, reason):
        return self.store.transfer_to_human(account_id, reason)


def build_backend() -> TelecomBackend:
    return InProcessBackend() if SETTINGS.backend_mode == "inprocess" else HttpBackend()
