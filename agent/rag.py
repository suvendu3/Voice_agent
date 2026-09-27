"""Knowledge base retrieval (RAG) over plan / coverage / roaming / billing docs.

Primary local store: ChromaDB with its local embedding function. Optional pgvector is
supported for a shared deployment. BM25 remains the no-network fallback and test adapter.
"""
from __future__ import annotations

import asyncio
import logging
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .config import SETTINGS

log = logging.getLogger("agent.rag")
KB_DIR = Path(__file__).resolve().parent.parent / "kb" / "docs"


@dataclass
class Chunk:
    doc: str
    section: str
    text: str
    score: float = 0.0


def chunk_markdown(doc_name: str, md: str, max_chars: int = 900) -> list[Chunk]:
    chunks: list[Chunk] = []
    section, buf = doc_name, []

    def flush():
        body = "\n".join(buf).strip()
        while body:
            chunks.append(Chunk(doc_name, section, body[:max_chars]))
            body = body[max_chars:]

    for line in md.splitlines():
        if line.startswith("#"):
            flush()
            buf = []
            section = line.lstrip("#").strip()
        else:
            buf.append(line)
    flush()
    return [c for c in chunks if len(c.text) > 20]


def load_chunks(kb_dir: Path = KB_DIR) -> list[Chunk]:
    out: list[Chunk] = []
    for p in sorted(kb_dir.glob("*.md")):
        if p.name.lower() == "readme.md":
            continue
        out.extend(chunk_markdown(p.stem, p.read_text(encoding="utf-8")))
    return out


_TOKEN = re.compile(r"[a-z0-9]+")


def _tok(s: str) -> list[str]:
    return _TOKEN.findall(s.lower())


class Retriever(Protocol):
    async def search(self, query: str, k: int = 3) -> list[Chunk]: ...


class BM25Retriever:
    def __init__(self, chunks: list[Chunk] | None = None, k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks if chunks is not None else load_chunks()
        self.k1, self.b = k1, b
        self._docs = [_tok(c.section + " " + c.text) for c in self.chunks]
        self._avg = sum(map(len, self._docs)) / max(len(self._docs), 1)
        df: Counter = Counter()
        for d in self._docs:
            df.update(set(d))
        n = len(self._docs)
        self._idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self._tf = [Counter(d) for d in self._docs]

    async def search(self, query: str, k: int = 3) -> list[Chunk]:
        q = _tok(query)
        scored = []
        for i, tf in enumerate(self._tf):
            dl = len(self._docs[i])
            s = sum(self._idf.get(t, 0) * tf[t] * (self.k1 + 1) /
                    (tf[t] + self.k1 * (1 - self.b + self.b * dl / self._avg)) for t in q if t in tf)
            if s > 0:
                scored.append((s, i))
        scored.sort(reverse=True)
        return [Chunk(**{**self.chunks[i].__dict__, "score": round(s, 3)}) for s, i in scored[:k]]


class ChromaRetriever:
    """Persistent local Chroma collection. Embeddings are computed locally by Chroma."""

    def __init__(self, path: str, collection_name: str = "telecom_kb",
                 fallback: Retriever | None = None):
        self.path = path
        self.collection_name = collection_name
        self.fallback = fallback or BM25Retriever()
        self._collection = None

    def _get_collection(self):
        if self._collection is None:
            import chromadb
            if SETTINGS.chroma_host:
                client = chromadb.HttpClient(host=SETTINGS.chroma_host, port=SETTINGS.chroma_port)
            else:
                client = chromadb.PersistentClient(path=self.path)
            self._collection = client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    async def search(self, query: str, k: int = 3) -> list[Chunk]:
        try:
            collection = self._get_collection()
            count = await asyncio.to_thread(collection.count)
            if count == 0:
                return await self.fallback.search(query, k)
            result = await asyncio.to_thread(
                collection.query, query_texts=[query], n_results=min(k, count)
            )
            ids = result.get("ids", [[]])[0]
            docs = result.get("documents", [[]])[0]
            metadatas = result.get("metadatas", [[]])[0]
            distances = result.get("distances", [[]])[0]
            chunks = [
                Chunk(
                    doc=meta.get("doc", "knowledge-base"),
                    section=meta.get("section", ""),
                    text=doc,
                    score=round(1.0 - distance, 3),
                )
                for doc, meta, distance in zip(docs, metadatas, distances)
            ]
            return chunks or await self.fallback.search(query, k)
        except Exception as e:
            log.warning("ChromaDB search failed, falling back to BM25: %s", e)
            return await self.fallback.search(query, k)


async def embed(texts: list[str]) -> list[list[float]]:
    if SETTINGS.llm_provider == "azure":
        from openai import AsyncAzureOpenAI
        client = AsyncAzureOpenAI(azure_endpoint=SETTINGS.azure_openai_endpoint,
                                  api_version=SETTINGS.azure_openai_api_version)
    else:
        from openai import AsyncOpenAI
        client = AsyncOpenAI()
    resp = await client.embeddings.create(model=SETTINGS.embedding_model, input=texts)
    return [d.embedding for d in resp.data]


class PgVectorRetriever:
    def __init__(self, dsn: str, fallback: Retriever | None = None):
        self.dsn = dsn
        self.fallback = fallback or BM25Retriever()
        self._pool = None

    async def search(self, query: str, k: int = 3) -> list[Chunk]:
        try:
            import asyncpg
            if self._pool is None:
                self._pool = await asyncpg.create_pool(self.dsn, min_size=1, max_size=4, command_timeout=1.5)
            [vec] = await embed([query])
            rows = await self._pool.fetch(
                "SELECT doc, section, content, 1 - (embedding <=> $1::vector) AS score "
                "FROM kb_chunks ORDER BY embedding <=> $1::vector LIMIT $2",
                "[" + ",".join(f"{x:.6f}" for x in vec) + "]", k)
            if rows:
                return [Chunk(r["doc"], r["section"], r["content"], float(r["score"])) for r in rows]
        except Exception as e:
            log.warning("pgvector search failed, falling back to BM25: %s", e)
        return await self.fallback.search(query, k)


def build_retriever() -> Retriever:
    if SETTINGS.rag_backend == "pgvector" and SETTINGS.postgres_dsn:
        return PgVectorRetriever(SETTINGS.postgres_dsn)
    if SETTINGS.rag_backend == "chroma":
        return ChromaRetriever(SETTINGS.chroma_path, SETTINGS.chroma_collection)
    return BM25Retriever()


def format_context(chunks: list[Chunk]) -> str:
    if not chunks:
        return "NO_RELEVANT_DOCUMENTS"
    return "\n\n".join(f"[{c.doc} > {c.section}]\n{c.text}" for c in chunks)
