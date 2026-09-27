"""Long-term memory of caller history.

Redis = hot cache of the last interactions (TTL); Postgres = durable store with retention purge.
Only redacted summaries are stored (data minimisation, DPDP/GDPR). Falls back to in-memory.
"""
from __future__ import annotations

import json
import logging
import time
from typing import Any, Protocol

from .config import SETTINGS
from .guardrails import redact

log = logging.getLogger("agent.memory")


class LongTermMemory(Protocol):
    async def load(self, account_id: str) -> list[dict[str, Any]]: ...
    async def save(self, account_id: str, record: dict[str, Any]) -> None: ...
    async def forget(self, account_id: str) -> None: ...


def summarize_history(records: list[dict[str, Any]]) -> str | None:
    if not records:
        return None
    last = records[-3:]
    return " | ".join(f"{time.strftime('%Y-%m-%d', time.gmtime(r.get('at', 0)))}: {r.get('summary', '')}"
                      for r in last)


class InMemoryMemory:
    def __init__(self) -> None:
        self._data: dict[str, list[dict[str, Any]]] = {}

    async def load(self, account_id):
        return list(self._data.get(account_id, []))

    async def save(self, account_id, record):
        rec = {**record, "summary": redact(record.get("summary", "")), "at": record.get("at", time.time())}
        self._data.setdefault(account_id, []).append(rec)

    async def forget(self, account_id):
        self._data.pop(account_id, None)


class RedisPostgresMemory:
    SCHEMA = """
    CREATE TABLE IF NOT EXISTS caller_history (
        id BIGSERIAL PRIMARY KEY,
        account_id TEXT NOT NULL,
        call_id TEXT,
        summary TEXT NOT NULL,
        intents TEXT[],
        outcome TEXT,
        at TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE INDEX IF NOT EXISTS idx_caller_history_acct ON caller_history(account_id, at DESC);
    """

    def __init__(self, redis_url: str, dsn: str):
        self.redis_url, self.dsn = redis_url, dsn
        self._redis = None
        self._pool = None

    async def _init(self):
        if self._redis is None and self.redis_url:
            import redis.asyncio as aioredis
            self._redis = aioredis.from_url(self.redis_url, decode_responses=True)
        if self._pool is None and self.dsn:
            import asyncpg
            self._pool = await asyncpg.create_pool(self.dsn, min_size=1, max_size=5, command_timeout=2)
            async with self._pool.acquire() as c:
                await c.execute(self.SCHEMA)
                await c.execute("DELETE FROM caller_history WHERE at < now() - make_interval(days => $1)",
                                SETTINGS.memory_retention_days)

    async def load(self, account_id):
        try:
            await self._init()
            if self._redis:
                cached = await self._redis.lrange(f"hist:{account_id}", -5, -1)
                if cached:
                    return [json.loads(x) for x in cached]
            if self._pool:
                rows = await self._pool.fetch(
                    "SELECT call_id, summary, outcome, extract(epoch from at) AS at FROM caller_history "
                    "WHERE account_id=$1 ORDER BY at DESC LIMIT 5", account_id)
                return [dict(r) for r in reversed(rows)]
        except Exception as e:  # degrade gracefully — memory is non-critical
            log.warning("memory load failed: %s", e)
        return []

    async def save(self, account_id, record):
        rec = {"call_id": record.get("call_id"), "summary": redact(record.get("summary", "")),
               "outcome": record.get("outcome"), "intents": record.get("intents", []),
               "at": record.get("at", time.time())}
        try:
            await self._init()
            if self._redis:
                key = f"hist:{account_id}"
                await self._redis.rpush(key, json.dumps(rec))
                await self._redis.ltrim(key, -10, -1)
                await self._redis.expire(key, SETTINGS.memory_retention_days * 86400)
            if self._pool:
                await self._pool.execute(
                    "INSERT INTO caller_history(account_id, call_id, summary, intents, outcome) "
                    "VALUES($1,$2,$3,$4,$5)", account_id, rec["call_id"], rec["summary"], rec["intents"],
                    rec["outcome"])
        except Exception as e:
            log.warning("memory save failed: %s", e)

    async def forget(self, account_id):
        """Right to erasure (DPDP s.12 / GDPR art.17)."""
        await self._init()
        if self._redis:
            await self._redis.delete(f"hist:{account_id}")
        if self._pool:
            await self._pool.execute("DELETE FROM caller_history WHERE account_id=$1", account_id)


def build_memory() -> LongTermMemory:
    if SETTINGS.redis_url or SETTINGS.postgres_dsn:
        return RedisPostgresMemory(SETTINGS.redis_url, SETTINGS.postgres_dsn)
    return InMemoryMemory()
