"""In-memory data store backing the mock CRM / billing / calendar / payment services.

Deliberately realistic shapes so the real systems can be swapped in behind the same API.
"""
from __future__ import annotations

import itertools
import os
import threading
import uuid
from datetime import datetime, time as datetime_time, timedelta, timezone
from typing import Any

PLANS: dict[str, dict[str, Any]] = {
    "BASIC-199": {"plan_id": "BASIC-199", "name": "Basic 199", "price_inr": 199, "data_gb_per_day": 1.0,
                  "validity_days": 28, "voice": "Unlimited", "sms_per_day": 100, "roaming": False, "5g": False},
    "SMART-399": {"plan_id": "SMART-399", "name": "Smart 399", "price_inr": 399, "data_gb_per_day": 2.0,
                  "validity_days": 28, "voice": "Unlimited", "sms_per_day": 100, "roaming": False, "5g": True},
    "MAX-599": {"plan_id": "MAX-599", "name": "Max 599", "price_inr": 599, "data_gb_per_day": 3.0,
                "validity_days": 28, "voice": "Unlimited", "sms_per_day": 100, "roaming": True, "5g": True},
    "GLOBAL-2999": {"plan_id": "GLOBAL-2999", "name": "Global Roamer 2999", "price_inr": 2999,
                    "data_gb_per_day": 2.0, "validity_days": 30, "voice": "Unlimited + 100 intl min",
                    "sms_per_day": 100, "roaming": True, "5g": True},
}

COVERAGE: dict[str, dict[str, Any]] = {
    "560001": {"city": "Bengaluru", "4g": "excellent", "5g": "available", "outage": None},
    "500081": {"city": "Hyderabad", "4g": "excellent", "5g": "available", "outage": None},
    "400001": {"city": "Mumbai", "4g": "good", "5g": "available",
               "outage": "Planned maintenance 01:00-04:00 IST tonight"},
    "110001": {"city": "New Delhi", "4g": "excellent", "5g": "available", "outage": None},
    "781001": {"city": "Guwahati", "4g": "good", "5g": "not_available", "outage": None},
    "194101": {"city": "Leh", "4g": "limited", "5g": "not_available", "outage": None},
}


def _seed_customers() -> dict[str, dict[str, Any]]:
    return {
        "+919876543210": {"account_id": "ACC1001", "name": "Priya Sharma", "phone": "+919876543210",
                          "pin": "4321", "plan_id": "SMART-399", "status": "active", "balance_due_inr": 0,
                          "pincode": "560001", "language": "en"},
        "+919812345678": {"account_id": "ACC1002", "name": "Rahul Verma", "phone": "+919812345678",
                          "pin": "1111", "plan_id": "BASIC-199", "status": "active", "balance_due_inr": 450,
                          "pincode": "500081", "language": "en"},
        "+14155550100": {"account_id": "ACC1003", "name": "Alex Johnson", "phone": "+14155550100",
                         "pin": "2468", "plan_id": "MAX-599", "status": "suspended", "balance_due_inr": 1198,
                         "pincode": "400001", "language": "en"},
    }


def _seed_usage() -> dict[str, dict[str, Any]]:
    return {
        "ACC1001": {"data_used_gb": 38.4, "data_quota_gb": 56.0, "voice_minutes": 612, "sms": 40,
                    "cycle_ends": "2026-10-05"},
        "ACC1002": {"data_used_gb": 27.9, "data_quota_gb": 28.0, "voice_minutes": 210, "sms": 12,
                    "cycle_ends": "2026-10-01"},
        "ACC1003": {"data_used_gb": 70.2, "data_quota_gb": 84.0, "voice_minutes": 1440, "sms": 88,
                    "cycle_ends": "2026-09-30"},
    }


class Store:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        self.customers = _seed_customers()
        self.usage = _seed_usage()
        self.appointments: list[dict[str, Any]] = []
        self.tickets: list[dict[str, Any]] = []
        self.payments: list[dict[str, Any]] = []
        self.plan_changes: list[dict[str, Any]] = []
        self._ticket_seq = itertools.count(5001)

    # --- CRM ---
    def get_customer(self, phone: str) -> dict[str, Any] | None:
        c = self.customers.get(normalize_phone(phone))
        return {k: v for k, v in c.items() if k != "pin"} if c else None

    def verify_pin(self, phone: str, pin: str) -> bool:
        c = self.customers.get(normalize_phone(phone))
        return bool(c and c["pin"] == pin.strip())

    def _by_account(self, account_id: str) -> dict[str, Any] | None:
        return next((c for c in self.customers.values() if c["account_id"] == account_id), None)

    def get_usage(self, account_id: str) -> dict[str, Any] | None:
        u = self.usage.get(account_id)
        return {"account_id": account_id, **u} if u else None

    def change_plan(self, account_id: str, plan_id: str) -> dict[str, Any]:
        with self._lock:
            c = self._by_account(account_id)
            if not c:
                raise KeyError("account_not_found")
            if plan_id not in PLANS:
                raise ValueError("invalid_plan")
            old = c["plan_id"]
            effective = "immediately" if PLANS[plan_id]["price_inr"] > PLANS[old]["price_inr"] else "next_renewal"
            if effective == "immediately":
                c["plan_id"] = plan_id
            rec = {"change_id": f"CHG-{uuid.uuid4().hex[:8].upper()}", "account_id": account_id,
                   "from_plan": old, "to_plan": plan_id, "effective": effective, "at": _now()}
            self.plan_changes.append(rec)
            return rec

    # --- Calendar ---
    def available_slots(self, kind: str = "callback") -> list[str]:
        tz = timezone(timedelta(hours=5, minutes=30))
        today = datetime.now(tz).date()
        taken = {a["slot"] for a in self.appointments}
        slots = []
        for day_offset in range(1, 8):
            day = today + timedelta(days=day_offset)
            for hour in (9, 11, 13, 15, 17):
                slot = datetime.combine(day, datetime_time(hour, tzinfo=tz)).isoformat()
                if slot not in taken:
                    slots.append(slot)
                if len(slots) == 6:
                    return slots
        return slots

    def book_appointment(self, account_id: str, slot: str, kind: str, notes: str = "") -> dict[str, Any]:
        with self._lock:
            if slot in {a["slot"] for a in self.appointments}:
                raise ValueError("slot_taken")
            rec = {"appointment_id": f"APT-{uuid.uuid4().hex[:6].upper()}", "account_id": account_id,
                   "slot": slot, "kind": kind, "notes": notes, "status": "confirmed"}
            self.appointments.append(rec)
            return rec

    # --- Payments ---
    def create_payment_link(self, account_id: str, amount_inr: float) -> dict[str, Any]:
        if amount_inr <= 0 or amount_inr > 100000:
            raise ValueError("invalid_amount")
        pid = f"PAY-{uuid.uuid4().hex[:8].upper()}"
        rec = {"payment_id": pid, "account_id": account_id, "amount_inr": round(amount_inr, 2),
               "url": f"https://pay.example-telecom.in/l/{pid}", "status": "link_sent_sms",
               "expires_in_minutes": 30}
        self.payments.append(rec)
        return rec

    # --- Ticketing / contact centre ---
    def create_ticket(self, account_id: str | None, category: str, summary: str,
                      priority: str = "normal") -> dict[str, Any]:
        rec = {"ticket_id": f"TKT-{next(self._ticket_seq)}", "account_id": account_id, "category": category,
               "summary": summary, "priority": priority, "status": "open", "at": _now()}
        self.tickets.append(rec)
        return rec

    def transfer_to_human(self, account_id: str | None, reason: str) -> dict[str, Any]:
        return {"queue": "tier1-support", "estimated_wait_seconds": 90, "reason": reason,
                "sip_transfer_to": os.getenv("HUMAN_TRANSFER_NUMBER", "tel:+918000000000"),
                "account_id": account_id}


def normalize_phone(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit() or ch == "+")
    if not digits.startswith("+") and len(digits) == 10:
        digits = "+91" + digits
    elif not digits.startswith("+") and digits:
        digits = "+" + digits
    return digits


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


STORE = Store()
