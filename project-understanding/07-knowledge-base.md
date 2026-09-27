# 07 — Knowledge base and retrieval

## Purpose

The RAG path grounds answers about plans, coverage, roaming, billing and operating policy in
approved Markdown files. `agent/rag.py` loads/chunks Markdown and implements ChromaDB, pgvector and
BM25 retrievers. `kb/ingest.py` builds the persistent index. Tool calls request retrieval through
`ToolExecutor.search_knowledge_base`.

```text
kb/docs/*.md -> section chunks -> local/shared ChromaDB
                              -> query embedding -> top-k snippets
                              -> model context with source and heading
```

## Default: local ChromaDB

`RAG_BACKEND=chroma`, `CHROMA_PATH=./data/chroma`,
`CHROMA_COLLECTION=telecom_kb`. Chroma computes embeddings with its default local model; first
ingest may download that model. The included Compose stack offers a shared persistent Chroma
service; set `CHROMA_HOST=chroma` and port 8000 so ingestion and workers use the same data.

```powershell
python -m kb.ingest --dry-run
python -m kb.ingest --backend chroma
python -c "import asyncio; from agent.rag import ChromaRetriever; print(asyncio.run(ChromaRetriever('./data/chroma').search('international roaming price')))"
```

## Alternatives and degradation

Set `RAG_BACKEND=pgvector` with `POSTGRES_DSN` and compatible 1536-dimensional embeddings for
pgvector. BM25 provides deterministic local retrieval in tests and fallback when a vector backend
is unavailable. An empty result or fallback must not be described as sourced policy.

## Validation

```powershell
python -m pytest -q tests/test_rag.py
python -m kb.ingest --dry-run
python -m kb.ingest --backend chroma
```

Read [source document ownership](08-kb-source-documents.md) before changing the corpus and the
[KB module README](../kb/README.md) for more detail.
