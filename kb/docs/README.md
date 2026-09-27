# Knowledge document ownership

These Markdown files are the demo's policy/product source of truth for RAG. `kb.ingest` chunks
headings into ChromaDB. Update the source file first, review the factual changes, and re-ingest.

| File | Contents |
|---|---|
| `plans.md` | Plan features/prices, data add-ons and plan recommendations |
| `coverage.md` | Network claims, PIN-code checks, maintenance and troubleshooting |
| `roaming.md` | Domestic and international roaming packs/rates |
| `billing.md` | Due dates, payment safety, suspension, refunds and auto-pay |
| `policies.md` | Verification, escalation, appointments and demo privacy rules |

All values are fictional fixtures for this reference project. They must be validated and replaced
with approved, versioned company policies before use with customers.

## Change and validate a document

1. Edit the relevant Markdown source; include a descriptive `##` section heading.
2. Verify price units, date validity, eligibility and any cross-document consistency.
3. Preview chunk generation:

   ```powershell
   python -m kb.ingest --dry-run
   ```

4. Rebuild the selected vector index:

   ```powershell
   python -m kb.ingest --backend chroma
   ```

5. Test a representative retrieval query and run `python -m pytest -q tests/test_rag.py`.

Avoid including personal data, operational secrets or customer-specific records in this directory.
