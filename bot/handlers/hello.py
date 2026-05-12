"""Команда приветствия."""

from telegram import Update
from telegram.ext import ContextTypes


async def hello_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ответ на /hello."""
    if update.message:
        await update.message.reply_text("HI!")
