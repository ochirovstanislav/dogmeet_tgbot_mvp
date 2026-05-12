"""Команда /hello."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router(name="hello")


@router.message(Command("hello"))
async def cmd_hello(message: Message) -> None:
    await message.answer("HI!")
