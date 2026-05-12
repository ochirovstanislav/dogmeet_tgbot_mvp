"""Пул соединений asyncpg."""

from __future__ import annotations

import asyncpg


async def create_pool(dsn: str) -> asyncpg.Pool:
    # statement_cache_size=0 — совместимость с PgBouncer (transaction mode) на Railway.
    return await asyncpg.create_pool(
        dsn,
        min_size=1,
        max_size=10,
        command_timeout=60,
        statement_cache_size=0,
        timeout=30,
    )


async def close_pool(pool: asyncpg.Pool | None) -> None:
    if pool is not None:
        await pool.close()
