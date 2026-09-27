# 02 — Agent tools and business boundary

## Purpose

`agent/tools/executor.py` is the policy-bearing adapter between the model's typed tool requests
and the telecom backend. `support_agent.py` contains thin LiveKit function wrappers. The backend
interface lives in `agent/backend.py`; implementations are swappable without rewriting prompt
or tool orchestration.

## Available operations

| Operation | Private account data? | Write? | Caller confirmation? |
|---|---:|---:|---:|
| `get_customer(phone)` | No, limited lookup result | No | No |
| `verify_identity(pin)` | Verifies only | No | No |
| `get_plans()` | No | No | No |
| `check_coverage(pincode)` | No | No | No |
| `get_usage(account_id)` | Yes | No | No |
| `change_plan(account_id, plan_id)` | Yes | Yes | Yes |
| `book_appointment(slot)` | Yes | Yes | Yes |
| `create_payment_link(amount)` | Yes | Yes | Yes |
| `create_ticket()` | Potentially | Yes | Yes |
| `transfer_to_human()` | No | External handoff | No |

The actual executor uses the verified account stored in `CallState` instead of relying on the model
to supply arbitrary account IDs.

## Two-phase confirmation

1. The first write call validates the arguments and returns a plain-language confirmation summary.
   No backend mutation occurs.
2. The next caller transcript must be clearly affirmative; other responses clear the pending action.
3. The model must repeat the tool call with identical relevant arguments and `confirmed=true`.
4. The executor checks both the server-recorded caller affirmation and the matching, unexpired
   pending action before performing the write.

Every new mutation needs tests for no confirmation, denial, mismatched parameters, affirmative
confirmation, unverified caller and backend failure.

## HTTP behavior

`HttpBackend` uses a timeout and bounded retries for idempotent reads. Non-idempotent writes are
not blindly retried because that could duplicate a plan change, appointment or payment request.
Expected backend failures use `BackendError`; responses returned to the model should be minimized
and avoid secrets or unnecessary personal data.

## Add a tool safely

1. Add the typed backend protocol method and implement it for HTTP and in-process backends.
2. Add input validation, authorization and safe result shaping in `ToolExecutor`.
3. Require explicit confirmation for state-changing actions.
4. Add the LiveKit `@function_tool` adapter with specific field descriptions.
5. Add tool-focused tests and update the agent prompt and docs.
6. Run `python -m pytest -q tests/test_tools.py`.

See [source guide](../agent/tools/README.md).
