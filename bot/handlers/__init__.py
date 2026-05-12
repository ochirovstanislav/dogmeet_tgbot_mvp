"""Регистрация роутеров."""

from aiogram import Dispatcher

from bot.handlers import hello, profile


def register_handlers(dp: Dispatcher) -> None:
    dp.include_router(profile.router)
    dp.include_router(hello.router)
