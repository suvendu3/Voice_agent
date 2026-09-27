# Knowledge base and retrieval

This module turns policy/product Markdown under `kb/docs/` into retrievable snippets. The
`README.md` in that folder explains document ownership and is intentionally excluded from indexing.
Retrieval supports a persistent local ChromaDB collection by default, optional shared ChromaDB HTTP
mode, optional pgvector, and deterministic BM25 fallback for tests or service degradation.

## Data flow

```text
kb/docs/*.md
    -> agent.rag.load_chunks / chunk_markdown
    -> kb.ingest
       -> ChromaDB local embedding function (default)
       -> or pgvector + configured OpenAI-compatible embeddings
    -> ToolExecutor.search_knowledge_base
    -> selected snippets + source labels -> LLM
```

## Ingest and query

From repository root:

```powershell
python -m kb.ingest --dry-run
python -m kb.ingest --backend chroma
python -c "import asyncio; from agent.rag import ChromaRetriever; print(asyncio.run(ChromaRetriever('./data/chroma').search('Smart plan roaming')))"
```

`RAG_BACKEND=chroma` is the default. Set `CHROMA_PATH` for an embedded database. To use the
shared Chroma service, set `CHROMA_HOST` and `CHROMA_PORT`; ingestion and the worker must use the
same endpoint and collection. Local embeddings use Chroma's default all-MiniLM model and download
model data on first use. `CHROMA_COLLECTION` defaults to `telecom_kb`.

For pgvector, set `RAG_BACKEND=pgvector`, `POSTGRES_DSN`, the correct embedding deployment and
credentials, then run `python -m kb.ingest --backend pgvector`. The current schema assumes
1536-dimensional vectors; choose a compatible embedding model or update schema/query dimension
together.

## Source documents

See [kb/docs/README.md](docs/README.md) for ownership and review rules. Do not put customer PII,
secrets, unapproved tariffs, internal-only escalation procedures or expired offer data in the
retrieval corpus. Each snippet includes document and heading metadata for attribution.

## Failure behavior

Empty Chroma collections and Chroma exceptions fall back to BM25. pgvector connection/query errors
also fall back to BM25. This preserves useful local behavior but can reduce semantic recall; monitor
retrieval health and do not treat an empty result as evidence a policy does not exist.

## Validation

```powershell
python -m pytest -q tests/test_rag.py
python -m kb.ingest --dry-run
python -m kb.ingest --backend chroma
```

After adding or revising KB files, re-ingest the documents and run representative queries covering
plans, coverage, roaming, billing, identity policies and appointments.
