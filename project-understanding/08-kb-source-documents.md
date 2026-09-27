# 08 — Knowledge source documents

## Document catalogue

| Document | Source content |
|---|---|
| `plans.md` | Fictional tariffs, data allotments, roaming and plan-change policies |
| `coverage.md` | Fictional coverage claims, postcode lookup, maintenance and troubleshooting |
| `roaming.md` | Roaming packs, geographies and pay-as-you-go rates |
| `billing.md` | Bill due dates, payment rules, suspension, refunds and auto-pay |
| `policies.md` | PIN verification, escalation, technician visits and demo privacy wording |

`kb/docs/README.md` describes document ownership; it is intentionally not indexed as customer
knowledge. The actual values are fictional fixtures and must be replaced with legally approved,
versioned operator data before any customer-facing launch.

## Safe edit workflow

1. Change the relevant source Markdown, not the generated vector database.
2. Keep descriptive `##` headings, explicit currency/validity, scope and effective date.
3. Review related source documents for conflicting numbers or policies.
4. Run `python -m kb.ingest --dry-run`.
5. Re-ingest Chroma and test retrieval queries and `tests/test_rag.py`.

Never put customer-specific information, secrets, internal access details, expired offers or
unapproved facts into the RAG corpus.
