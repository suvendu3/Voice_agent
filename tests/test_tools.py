from __future__ import annotations

import pytest

from agent.backend import InProcessBackend
from agent.rag import BM25Retriever, load_chunks
from agent.state import CallState
from agent.tools.executor import ToolExecutor
from services.mock_crm.store import STORE


@pytest.fixture
def executor():
    STORE.reset()
    state = CallState(caller_phone="+919876543210")
    return ToolExecutor(InProcessBackend(), BM25Retriever(load_chunks()), state)


@pytest.mark.asyncio
async def test_identity_gates_private_usage(executor):
    denied = await executor.get_usage()
    assert denied["error"] == "not_verified"
    await executor.lookup_caller()
    verified = await executor.verify_identity("4321")
    assert verified["status"] == "verified"
    usage = await executor.get_usage()
    assert usage["data_used_gb"] == 38.4


@pytest.mark.asyncio
async def test_failed_identity_limited_to_three_attempts(executor):
    await executor.lookup_caller()
    assert (await executor.verify_identity("0000"))["attempts_left"] == 2
    assert (await executor.verify_identity("0000"))["attempts_left"] == 1
    assert (await executor.verify_identity("0000"))["error"] == "locked"
    assert (await executor.verify_identity("4321"))["error"] == "locked"


@pytest.mark.asyncio
async def test_plan_change_requires_confirmation_on_separate_turn(executor):
    await executor.lookup_caller()
    await executor.verify_identity("4321")
    first = await executor.change_plan("MAX-599")
    assert first["status"] == "confirmation_required"
    assert STORE.customers["+919876543210"]["plan_id"] == "SMART-399"

    executor.state.user_confirmed_turn = True
    second = await executor.change_plan("MAX-599", confirmed=True)
    assert second["status"] == "done"
    assert STORE.customers["+919876543210"]["plan_id"] == "MAX-599"


@pytest.mark.asyncio
async def test_downgrade_takes_effect_at_renewal(executor):
    await executor.lookup_caller("+919876543210")
    await executor.verify_identity("4321")
    await executor.change_plan("BASIC-199")
    executor.state.user_confirmed_turn = True
    result = await executor.change_plan("BASIC-199", confirmed=True)
    assert result["effective"] == "next_renewal"
    assert STORE.customers["+919876543210"]["plan_id"] == "SMART-399"


@pytest.mark.asyncio
async def test_payment_link_requires_confirmation_and_never_returns_url(executor):
    await executor.lookup_caller("+919812345678")
    await executor.verify_identity("1111")
    first = await executor.create_payment_link()
    assert first["status"] == "confirmation_required"
    executor.state.user_confirmed_turn = True
    result = await executor.create_payment_link(confirmed=True)
    assert result["status"] == "done"
    assert result["amount_inr"] == 450
    assert "url" not in result


@pytest.mark.asyncio
async def test_appointment_rejects_unavailable_slot(executor):
    await executor.lookup_caller()
    await executor.verify_identity("4321")
    result = await executor.book_appointment("not-a-slot", kind="callback")
    assert result["error"] == "slot_unavailable"
    assert result["available_slots"]


@pytest.mark.asyncio
async def test_appointment_requires_confirmation(executor):
    await executor.lookup_caller()
    await executor.verify_identity("4321")
    slot = (await executor.get_available_slots("technician"))["slots"][0]
    first = await executor.book_appointment(slot, kind="technician")
    assert first["status"] == "confirmation_required"
    assert not STORE.appointments
    executor.state.user_confirmed_turn = True
    result = await executor.book_appointment(slot, kind="technician", confirmed=True)
    assert result["status"] == "done"
    assert result["slot"] == slot


@pytest.mark.asyncio
async def test_ticket_creation_requires_confirmation(executor):
    first = await executor.create_ticket("network", "Weak signal in home")
    assert first["status"] == "confirmation_required"
    assert not STORE.tickets
    executor.state.user_confirmed_turn = True
    result = await executor.create_ticket("network", "Weak signal in home", confirmed=True)
    assert result["status"] == "done"
    assert STORE.tickets[0]["category"] == "network"


@pytest.mark.asyncio
async def test_plan_and_coverage_knowledge_retrieval(executor):
    plans = await executor.get_plans()
    assert {p["plan_id"] for p in plans["plans"]} >= {"SMART-399", "MAX-599"}
    cov = await executor.check_coverage("560001")
    assert cov["city"] == "Bengaluru"
    docs = await executor.search_knowledge_base("international roaming charges")
    assert "roaming" in docs["context"].lower()
