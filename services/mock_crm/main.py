"""Mock CRM / billing / calendar / payments / contact-centre microservice (FastAPI).

Run: uvicorn services.mock_crm.main:app --port 8001
"""
from __future__ import annotations

import asyncio
import os
import random

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .store import COVERAGE, PLANS, STORE

app = FastAPI(title="Telecom Mock Backend", version="1.0")
API_KEY = os.getenv("MOCK_CRM_API_KEY", "dev-key")
LATENCY_MS = int(os.getenv("MOCK_CRM_LATENCY_MS", "40"))
FAILURE_RATE = float(os.getenv("MOCK_CRM_FAILURE_RATE", "0"))


async def _simulate(x_api_key: str | None) -> None:
    if x_api_key != API_KEY:
        raise HTTPException(401, "invalid api key")
    if LATENCY_MS:
        await asyncio.sleep(LATENCY_MS / 1000 * random.uniform(0.5, 1.5))
    if FAILURE_RATE and random.random() < FAILURE_RATE:
        raise HTTPException(503, "upstream unavailable")


class VerifyIn(BaseModel):
    phone: str
    pin: str = Field(min_length=4, max_length=6)


class PlanChangeIn(BaseModel):
    plan_id: str


class AppointmentIn(BaseModel):
    account_id: str
    slot: str
    kind: str = Field(pattern="^(callback|technician)$")
    notes: str = ""


class PaymentIn(BaseModel):
    account_id: str
    amount_inr: float


class TicketIn(BaseModel):
    account_id: str | None = None
    category: str
    summary: str
    priority: str = "normal"


class TransferIn(BaseModel):
    account_id: str | None = None
    reason: str


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/customers/{phone}")
async def get_customer(phone: str, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    c = STORE.get_customer(phone)
    if not c:
        raise HTTPException(404, "customer_not_found")
    return c


@app.post("/customers/verify")
async def verify(body: VerifyIn, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    return {"verified": STORE.verify_pin(body.phone, body.pin)}


@app.get("/plans")
async def plans(x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    return list(PLANS.values())


@app.get("/coverage/{pincode}")
async def coverage(pincode: str, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    cov = COVERAGE.get(pincode)
    if not cov:
        return {"pincode": pincode, "known": False, "4g": "unknown", "5g": "unknown", "outage": None}
    return {"pincode": pincode, "known": True, **cov}


@app.get("/accounts/{account_id}/usage")
async def usage(account_id: str, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    u = STORE.get_usage(account_id)
    if not u:
        raise HTTPException(404, "account_not_found")
    return u


@app.post("/accounts/{account_id}/plan")
async def change_plan(account_id: str, body: PlanChangeIn, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    try:
        return STORE.change_plan(account_id, body.plan_id)
    except KeyError:
        raise HTTPException(404, "account_not_found")
    except ValueError:
        raise HTTPException(422, "invalid_plan")


@app.get("/appointments/slots")
async def slots(kind: str = "callback", x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    return {"kind": kind, "slots": STORE.available_slots(kind)}


@app.post("/appointments")
async def book(body: AppointmentIn, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    try:
        return STORE.book_appointment(body.account_id, body.slot, body.kind, body.notes)
    except ValueError:
        raise HTTPException(409, "slot_taken")


@app.post("/payments/links")
async def payment_link(body: PaymentIn, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    try:
        return STORE.create_payment_link(body.account_id, body.amount_inr)
    except ValueError:
        raise HTTPException(422, "invalid_amount")


@app.post("/tickets")
async def ticket(body: TicketIn, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    return STORE.create_ticket(body.account_id, body.category, body.summary, body.priority)


@app.post("/contact-center/transfer")
async def transfer(body: TransferIn, x_api_key: str | None = Header(None)):
    await _simulate(x_api_key)
    return STORE.transfer_to_human(body.account_id, body.reason)


@app.post("/_test/reset")
async def reset():
    STORE.reset()
    return {"reset": True}
