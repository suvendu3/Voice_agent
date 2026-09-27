"""Ingest kb/docs/*.md into local ChromaDB or optional pgvector.

Usage:  python -m kb.ingest                 (uses local ChromaDB by default)
        python -m kb.ingest --backend chroma
        python -m kb.ingest --backend pgvector (requires POSTGRES_DSN + embedding credentials)
        python -m kb.ingest --dry-run
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.config import SETTINGS  # noqa: E402
from agent.rag import embed, load_chunks  # noqa: E402

DDL = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS kb_chunks (
    id BIGSERIAL PRIMARY KEY,
    doc TEXT NOT NULL,
    section TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding vector(1536) NOT NULL
);
CREATE INDEX IF NOT EXISTS kb_chunks_hnsw ON kb_chunks USING hnsw (embedding vector_cosine_ops);
"""


async def main(dry_run: bool, backend: str) -> None:
    chunks = load_chunks()
    print(f"loaded {len(chunks)} chunks from kb/docs")
    if dry_run:
        for c in chunks:
            print(f"- [{c.doc} > {c.section}] {c.text[:80]!r}")
        return
    if backend == "chroma":
        import chromadb
        from chromadb.errors import NotFoundError

        if SETTINGS.chroma_host:
            client = chromadb.HttpClient(host=SETTINGS.chroma_host, port=SETTINGS.chroma_port)
        else:
            client = chromadb.PersistentClient(path=SETTINGS.chroma_path)
        try:
            client.delete_collection(name=SETTINGS.chroma_collection)
        except NotFoundError:
            pass
        collection = client.get_or_create_collection(
            name=SETTINGS.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )
        if chunks:
            collection.upsert(
                ids=[f"{chunk.doc}:{i}" for i, chunk in enumerate(chunks)],
                documents=[chunk.text for chunk in chunks],
                metadatas=[{"doc": chunk.doc, "section": chunk.section} for chunk in chunks],
            )
        print(f"ingested {len(chunks)} chunks into ChromaDB at {SETTINGS.chroma_path}")
        return

    if backend != "pgvector":
        raise SystemExit("backend must be chroma or pgvector")
    if not SETTINGS.postgres_dsn:
        raise SystemExit("POSTGRES_DSN is not set")
    import asyncpg
    conn = await asyncpg.connect(SETTINGS.postgres_dsn)
    try:
        await conn.execute(DDL)
        vectors = []
        for i in range(0, len(chunks), 64):
            vectors += await embed([f"{c.section}\n{c.text}" for c in chunks[i:i + 64]])
        async with conn.transaction():
            await conn.execute("TRUNCATE kb_chunks")
            await conn.executemany(
                "INSERT INTO kb_chunks(doc, section, content, embedding) VALUES($1,$2,$3,$4::vector)",
                [(c.doc, c.section, c.text, "[" + ",".join(f"{x:.6f}" for x in v) + "]")
                 for c, v in zip(chunks, vectors)])
        print(f"ingested {len(chunks)} chunks into pgvector")
    finally:
        await conn.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--backend", choices=("chroma", "pgvector"), default=SETTINGS.rag_backend)
    args = ap.parse_args()
    asyncio.run(main(args.dry_run, args.backend))
