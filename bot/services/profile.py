"""Бизнес-логика анкеты: валидация, загрузка/сохранение, форматирование."""

from __future__ import annotations

import html
from collections.abc import Sequence
from typing import Any, Mapping

import asyncpg
from aiogram.types import PhotoSize

from bot.db import users as users_repo

PROMPT_PET_NAME = "Укажите <b>кличку питомца</b>."
PROMPT_BREED = "Укажите <b>породу</b>."
PROMPT_PHOTO = (
    "Пришлите <b>фото питомца</b>."
)
PROMPT_GENDER = "Укажите <b>пол</b> (м/ж)."
PROMPT_AGE = (
    "Укажите <b>возраст</b> (например: 1 год 3 месяца)."
)
PROMPT_COMMENTS = (
    "Напишите <b>комментарии или пожелания</b> к прогулкам/встречам, если они есть."
)

_MAX_LEN = 500


def validate_nonempty(raw: str | None, field_label: str) -> str:
    if raw is None:
        raise ValueError(f"Поле «{field_label}» не может быть пустым.")
    s = raw.strip()
    if not s:
        raise ValueError(f"Поле «{field_label}» не может быть пустым.")
    if len(s) > _MAX_LEN:
        raise ValueError(f"Слишком длинный текст (макс. {_MAX_LEN} символов).")
    return s


def validate_gender(raw: str | None) -> str:
    """Нормализованное значение: «м» или «ж»."""
    s = validate_nonempty(raw, "Пол").strip().lower()
    if s not in ("м", "ж"):
        raise ValueError("Пол укажите одной буквой: «м» или «ж».")
    return s


def photo_file_id_from_message_photo(
    message_photo: Sequence[PhotoSize] | None,
) -> str:
    """Берём file_id самого крупного размера (последний в списке Telegram)."""
    if not message_photo:
        raise ValueError("Нужно отправить фото.")
    last = message_photo[-1]
    fid = getattr(last, "file_id", None)
    if not fid or not str(fid).strip():
        raise ValueError("Не удалось получить файл фото. Отправьте другое фото.")
    return str(fid)


def format_profile_card(row: Mapping[str, Any]) -> str:
    pet_name = html.escape(str(row["pet_name"]))
    breed = html.escape(str(row["breed"]))
    gender = html.escape(str(row["gender"]))
    age = html.escape(str(row["age"]))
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
    photo_file_id: str,
    gender: str,
    age: str,
    comments: str,
) -> None:
    async with pool.acquire() as conn:
        await users_repo.upsert_profile(
            conn,
            telegram_id=telegram_id,
            pet_name=pet_name,
            breed=breed,
            photo_file_id=photo_file_id,
            gender=gender,
            age=age,
            comments=comments,
        )
