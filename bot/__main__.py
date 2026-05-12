"""
Точка входа: сборка приложения и long polling.

Запуск из корня репозитория:
  python -m bot
"""

from telegram.ext import Application, CommandHandler

from bot.config import get_bot_token
from bot.handlers.hello import hello_command


def main() -> None:
    token = get_bot_token()

    # Application — обёртка над Telegram Bot API: HTTP-клиент, очередь апдейтов, диспетчер хендлеров.
    app = Application.builder().token(token).build()

    # CommandHandler связывает имя команды (без слэша) с асинхронной функцией-обработчиком.
    app.add_handler(CommandHandler("hello", hello_command))

    # run_polling: бот сам запрашивает новые апдейты у Telegram (long polling).
    app.run_polling(allowed_updates=["message"])


if __name__ == "__main__":
    main()
