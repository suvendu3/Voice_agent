# Business tools

`executor.py` owns the typed business operations and is the enforcement point for authorization and
write safety. `support_agent.py` only adapts those methods to LiveKit `@function_tool` definitions;
provider/model changes should not change the business policy.

## Tool catalogue

| Operation | Backend method | Verification | Explicit confirmation |
|---|---|---:|---:|
| Caller lookup | `get_customer(phone)` | No; needed to begin verification | No |
| PIN verification | `verify_pin(phone, pin)` | This is the verification step | No |
| Plan list | `get_plans()` | No | No |
| Coverage | `check_coverage(pincode)` | No | No |
| Account usage/summary | `get_usage`, account summary | Yes | No |
| Plan change | `change_plan(account_id, plan_id)` | Yes | Yes |
| Appointment booking | `book_appointment(...)` | Yes | Yes |
| Payment link | `create_payment_link(...)` | Yes | Yes |
| Support ticket | `create_ticket(...)` | Yes when an account is loaded | Yes |
| Human transfer | `transfer_to_human(...)` | No | No |

`get_available_slots` is a read operation and returns a small selection of slots. The caller must
choose a returned slot before a booking can be confirmed.

## Two-phase writes

For a write, the first call creates a `PendingAction` containing action type, exact arguments and a
short expiry. The tool returns `confirmation_required`; no backend write occurs. The agent reads the
summary back. On the next caller turn, deterministic parsing sets `user_confirmed_turn` only for an
explicit affirmative response. A second tool call must carry matching arguments and
`confirmed=true`; only then does the executor invoke the backend. A different utterance clears the
pending action.

Tests assert that plan changes, tickets and bookings do not execute before confirmation. Extend this
gate for any new tool that mutates account or customer state.

## Backend contract and failures

`TelecomBackend` is a structural protocol in `agent/backend.py`. `HttpBackend` calls the FastAPI
mock API with a timeout, bounded retry for idempotent reads, and no blind retry for writes.
`InProcessBackend` is used for fast test runs. Use `BackendError` for expected upstream failures and
return bounded, non-sensitive error codes to the model.

## Add a tool safely

1. Add its typed method to the backend protocol and both mock implementations.
2. Add authorization, input validation, rate/size bounds and return-shape minimization to
   `ToolExecutor`.
3. If it writes data, use the confirmation gate and add positive, negative and mismatch tests.
4. Add a LiveKit wrapper with a precise docstring and Pydantic field descriptions.
5. Add the operation to the prompt and the appropriate module docs.
6. Run `python -m pytest -q tests/test_tools.py`.

Never let the model choose arbitrary account IDs when the verified session already holds one.
