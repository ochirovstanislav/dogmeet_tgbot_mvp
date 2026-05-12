"""Бизнес-логика анкеты: валидация, загрузка/сохранение, форматирование."""

from __future__ import annotations

import html
import re
from typing import Any, Mapping

import asyncpg

from bot.db import users as users_repo

PROMPT_PET_NAME = "Укажите <b>кличку питомца</b> одним сообщением."
PROMPT_BREED = "Укажите <b>породу</b>."
PROMPT_GENDER = "Укажите <b>пол</b> питомца (например: кобель / сука)."
PROMPT_AGE = "Укажите <b>возраст</b> целым числом лет (например: 2)."
PROMPT_COMMENTS = (
    "Напишите <b>комментарии или пожелания</b> к прогулкам/встречам. "
    "Если ничего нет — напишите, например: «нет»."
)

_MAX_LEN = 500
_AGE_MIN = 0
_AGE_MAX = 35


def validate_nonempty(raw: str | None, field_label: str) -> str:
    if raw is None:
        raise ValueError(f"Поле «{field_label}» не может быть пустым.")
    s = raw.strip()
    if not s:
        raise ValueError(f"Поле «{field_label}» не может быть пустым.")
    if len(s) > _MAX_LEN:
        raise ValueError(f"Слишком длинный текст (макс. {_MAX_LEN} символов).")
    return s


def validate_age(raw: str | None) -> int:
    s = validate_nonempty(raw, "Возраст")
    if not re.fullmatch(r"-?\d+", s):
        raise ValueError("Возраст укажите целым числом (например: 2).")
    age = int(s)
    if age < _AGE_MIN or age > _AGE_MAX:
        raise ValueError(f"Возраст должен быть от {_AGE_MIN} до {_AGE_MAX} лет.")
    return age


def format_profile_card(row: Mapping[str, Any]) -> str:
    pet_name = html.escape(str(row["pet_name"]))
    breed = html.escape(str(row["breed"]))
    gender = html.escape(str(row["gender"]))
    age = int(row["age"])
    comments = html.escape(str(row["comments"]))
    return (
        "🐶 <b>Анкета питомца</b>\n\n"
        f"Кличка: {pet_name}\n"
        f"Порода: {breed}\n"
        f"Пол: {gender}\n"
        f"Возраст: {age}\n"
        f"Комментарий: {comments}"
    )


async def get_profile(
    pool: asyncpg.Pool, telegram_id: int
) -> dict[str, Any] | None:
    async with pool.acquire() as conn:
        row = await users_repo.fetch_by_telegram_id(conn, telegram_id)
    if row is None:
        return None
    return users_repo.record_to_mapping(row)


async def save_profile(
    pool: asyncpg.Pool,
    *,
    telegram_id: int,
    pet_name: str,
    breed: str,
    gender: str,
    age: int,
    comments: str,
) -> None:
    async with pool.acquire() as conn:
        await users_repo.upsert_profile(
            conn,
            telegram_id=telegram_id,
            pet_name=pet_name,
            breed=breed,
            gender=gender,
            age=age,
            comments=comments,
        )
