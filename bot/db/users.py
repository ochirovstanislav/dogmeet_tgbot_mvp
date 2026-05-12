"""CRUD для таблицы users (только SQL + asyncpg)."""

from __future__ import annotations

from typing import Any

import asyncpg


async def fetch_by_telegram_id(
    conn: asyncpg.Connection, telegram_id: int
) -> asyncpg.Record | None:
    return await conn.fetchrow(
        """
        SELECT id, telegram_id, pet_name, breed, photo_file_id, gender, age, comments
        FROM users
        WHERE telegram_id = $1
        """,
        telegram_id,
    )


async def upsert_profile(
    conn: asyncpg.Connection,
    *,
    telegram_id: int,
    pet_name: str,
    breed: str,
    photo_file_id: str,
    gender: str,
    age: str,
    comments: str,
) -> None:
    await conn.execute(
        """
        INSERT INTO users (
            telegram_id, pet_name, breed, photo_file_id, gender, age, comments
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        ON CONFLICT (telegram_id) DO UPDATE SET
            pet_name = EXCLUDED.pet_name,
            breed = EXCLUDED.breed,
            photo_file_id = EXCLUDED.photo_file_id,
            gender = EXCLUDED.gender,
            age = EXCLUDED.age,
            comments = EXCLUDED.comments
        """,
        telegram_id,
        pet_name,
        breed,
        photo_file_id,
        gender,
        age,
        comments,
    )


def record_to_mapping(row: asyncpg.Record) -> dict[str, Any]:
    return dict(row)
