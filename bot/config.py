"""Загрузка настроек из переменных окружения."""

import os
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from dotenv import load_dotenv

load_dotenv()


def get_bot_token() -> str:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "Не задан BOT_TOKEN. Скопируйте .env.example в .env и вставьте токен от @BotFather."
        )
    return token


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError(
            "Не задан DATABASE_URL. Добавьте переменную в Railway или в локальный .env."
        )
    # Heroku/Railway иногда отдают postgres:// — asyncpg ожидает postgresql://
    if url.startswith("postgres://"):
        url = "postgresql://" + url.removeprefix("postgres://")

    # Публичные хосты Railway часто требуют TLS; без sslmode asyncpg может не поднять SSL.
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    q = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if "sslmode" not in q and (
        "railway.app" in host or "rlwy.net" in host or os.getenv("DATABASE_SSL_REQUIRE", "") == "1"
    ):
        q["sslmode"] = "require"
        url = urlunparse(
            (
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                parsed.params,
                urlencode(q),
                parsed.fragment,
            )
        )
    return url
