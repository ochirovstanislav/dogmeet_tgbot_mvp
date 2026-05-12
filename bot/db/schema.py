"""Создание таблиц при старте (идемпотентно)."""

from __future__ import annotations

import asyncpg

_USERS_DDL = """
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    telegram_id BIGINT NOT NULL UNIQUE,
    pet_name TEXT NOT NULL,
    breed TEXT NOT NULL,
    photo_file_id TEXT,
    gender TEXT NOT NULL,
    age TEXT NOT NULL,
    comments TEXT NOT NULL
);
"""

# Старые деплои могли создать age как INTEGER — приводим к TEXT без потери данных.
_AGE_TO_TEXT = """
DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'users'
      AND column_name = 'age'
      AND data_type = 'integer'
  ) THEN
    ALTER TABLE users ALTER COLUMN age TYPE TEXT USING age::text;
  END IF;
END $$;
"""

_ADD_PHOTO_COLUMN = """
ALTER TABLE users
ADD COLUMN IF NOT EXISTS photo_file_id TEXT;
"""


async def ensure_schema(pool: asyncpg.Pool) -> None:
    async with pool.acquire() as conn:
        await conn.execute(_USERS_DDL)
        await conn.execute(_AGE_TO_TEXT)
        await conn.execute(_ADD_PHOTO_COLUMN)
