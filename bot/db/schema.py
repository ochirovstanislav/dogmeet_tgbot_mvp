"""Создание таблиц при старте (идемпотентно)."""

from __future__ import annotations

import asyncpg

_USERS_DDL = """
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    telegram_id BIGINT NOT NULL UNIQUE,
    pet_name TEXT NOT NULL,
    breed TEXT NOT NULL,
    gender TEXT NOT NULL,
    age INTEGER NOT NULL,
    comments TEXT NOT NULL
);
"""


async def ensure_schema(pool: asyncpg.Pool) -> None:
    async with pool.acquire() as conn:
        await conn.execute(_USERS_DDL)
