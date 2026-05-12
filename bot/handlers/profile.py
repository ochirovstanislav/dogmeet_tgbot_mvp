"""Команда /new и пошаговое заполнение анкеты (FSM)."""

from __future__ import annotations

import logging
from typing import Any, Mapping

import asyncpg
from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.services import profile as profile_service
from bot.states.profile_form import ProfileForm

router = Router(name="profile")
log = logging.getLogger(__name__)

_TEXT_ONLY_HINT = "Ответьте текстом (без команд, начинающихся с /)."
_PHOTO_HINT = (
    "На этом шаге нужно <b>фото</b> питомца обычным изображением в чат "
    "(не текстом и не стикером)."
)
_COMMAND_DURING_FSM = (
    "Сейчас заполняется анкета. Ответьте на вопрос (или пришлите фото, если бот просит) "
    "или отправьте /cancel, чтобы выйти."
)


async def _send_profile_display(message: Message, row: Mapping[str, Any]) -> None:
    """Текстовая карточка; при наличии file_id — фото с подписью-карточкой."""
    card = profile_service.format_profile_card(row)
    fid = row.get("photo_file_id")
    if isinstance(fid, str) and fid.strip():
        await message.answer_photo(fid, caption=card, parse_mode="HTML")
    else:
        await message.answer(card, parse_mode="HTML")


@router.message(Command("new"))
async def cmd_new(
    message: Message,
    state: FSMContext,
    db_pool: asyncpg.Pool,
) -> None:
    if message.from_user is None:
        return

    existing = await profile_service.get_profile(db_pool, message.from_user.id)
    if existing is not None:
        await state.clear()
        await _send_profile_display(message, existing)
        await message.answer(
            "У вас уже есть анкета. Редактирование добавим позже — "
            "пока можно только просмотреть сохранённые данные."
        )
        return

    await state.clear()
    await state.set_state(ProfileForm.pet_name)
    await message.answer(
        "Создаём новую анкету. " + profile_service.PROMPT_PET_NAME,
        parse_mode="HTML",
    )


@router.message(Command("cancel"), StateFilter(ProfileForm))
async def cmd_cancel_fsm(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Заполнение анкеты отменено. Чтобы начать снова: /new")


@router.message(StateFilter(ProfileForm), F.text.startswith("/"))
async def command_during_profile(message: Message) -> None:
    await message.answer(_COMMAND_DURING_FSM)


@router.message(ProfileForm.pet_name, F.text, ~F.text.startswith("/"))
async def step_pet_name(
    message: Message,
    state: FSMContext,
) -> None:
    assert message.text is not None
    try:
        value = profile_service.validate_nonempty(message.text, "Кличка")
    except ValueError as e:
        await message.answer(str(e))
        return
    await state.update_data(pet_name=value)
    await state.set_state(ProfileForm.breed)
    await message.answer(profile_service.PROMPT_BREED, parse_mode="HTML")


@router.message(ProfileForm.breed, F.text, ~F.text.startswith("/"))
async def step_breed(message: Message, state: FSMContext) -> None:
    assert message.text is not None
    try:
        value = profile_service.validate_nonempty(message.text, "Порода")
    except ValueError as e:
        await message.answer(str(e))
        return
    await state.update_data(breed=value)
    await state.set_state(ProfileForm.photo)
    await message.answer(profile_service.PROMPT_PHOTO, parse_mode="HTML")


@router.message(ProfileForm.photo, F.photo)
async def step_photo(message: Message, state: FSMContext) -> None:
    assert message.photo is not None
    try:
        fid = profile_service.photo_file_id_from_message_photo(list(message.photo))
    except ValueError as e:
        await message.answer(str(e))
        return
    await state.update_data(photo_file_id=fid)
    await state.set_state(ProfileForm.gender)
    await message.answer(profile_service.PROMPT_GENDER, parse_mode="HTML")


@router.message(ProfileForm.gender, F.text, ~F.text.startswith("/"))
async def step_gender(message: Message, state: FSMContext) -> None:
    assert message.text is not None
    try:
        value = profile_service.validate_gender(message.text)
    except ValueError as e:
        await message.answer(str(e))
        return
    await state.update_data(gender=value)
    await state.set_state(ProfileForm.age)
    await message.answer(profile_service.PROMPT_AGE, parse_mode="HTML")


@router.message(ProfileForm.age, F.text, ~F.text.startswith("/"))
async def step_age(message: Message, state: FSMContext) -> None:
    assert message.text is not None
    try:
        value = profile_service.validate_nonempty(message.text, "Возраст")
    except ValueError as e:
        await message.answer(str(e))
        return
    await state.update_data(age=value)
    await state.set_state(ProfileForm.comments)
    await message.answer(profile_service.PROMPT_COMMENTS, parse_mode="HTML")


@router.message(ProfileForm.comments, F.text, ~F.text.startswith("/"))
async def step_comments(
    message: Message,
    state: FSMContext,
    db_pool: asyncpg.Pool,
) -> None:
    if message.from_user is None:
        return
    assert message.text is not None
    try:
        comments = profile_service.validate_nonempty(message.text, "Комментарий")
    except ValueError as e:
        await message.answer(str(e))
        return

    data = await state.get_data()
    pet_name = data.get("pet_name")
    breed = data.get("breed")
    photo_file_id = data.get("photo_file_id")
    gender = data.get("gender")
    age = data.get("age")
    if not isinstance(pet_name, str) or not isinstance(breed, str) or not isinstance(gender, str):
        log.error("FSM data incomplete for user %s", message.from_user.id)
        await state.clear()
        await message.answer("Что-то пошло не так. Начните заново: /new")
        return
    if not isinstance(age, str):
        log.error("FSM age missing for user %s", message.from_user.id)
        await state.clear()
        await message.answer("Что-то пошло не так. Начните заново: /new")
        return
    if not isinstance(photo_file_id, str) or not photo_file_id.strip():
        log.error("FSM photo missing for user %s", message.from_user.id)
        await state.clear()
        await message.answer("Что-то пошло не так. Начните заново: /new")
        return

    await profile_service.save_profile(
        db_pool,
        telegram_id=message.from_user.id,
        pet_name=pet_name,
        breed=breed,
        photo_file_id=photo_file_id,
        gender=gender,
        age=age,
        comments=comments,
    )
    await state.clear()

    row: dict[str, Any] = {
        "pet_name": pet_name,
        "breed": breed,
        "photo_file_id": photo_file_id,
        "gender": gender,
        "age": age,
        "comments": comments,
    }
    await message.answer("Анкета сохранена.")
    await _send_profile_display(message, row)


@router.message(StateFilter(ProfileForm))
async def step_non_text(message: Message, state: FSMContext) -> None:
    cur = await state.get_state()
    if cur == ProfileForm.photo.state:
        await message.answer(_PHOTO_HINT, parse_mode="HTML")
        return
    await message.answer(_TEXT_ONLY_HINT)
