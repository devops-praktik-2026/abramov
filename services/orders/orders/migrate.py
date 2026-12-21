"""Миграции структуры базы сервиса заказов.

Команда ставится вместе с пакетом:

    orders-migrate upgrade          применить все миграции
    orders-migrate status           код выхода 1, если есть неприменённые
    orders-migrate current          показать текущую ревизию
    orders-migrate downgrade 0001   вернуть схему к ревизии 0001

Адрес базы берётся из DATABASE_URL (или файла .env), как у самого сервиса.
Файлы миграций лежат внутри пакета (orders/migrations), поэтому команда
работает на сервере без исходников проекта.
"""

import argparse
import sys

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine

from orders.config import settings


def _config(database_url: str) -> Config:
    config = Config()
    config.set_main_option("script_location", "orders:migrations")
    # В настройках alembic знак % особый, а в пароле он может встретиться.
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    return config


def current(database_url: str) -> str | None:
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            return MigrationContext.configure(connection).get_current_revision()
    finally:
        engine.dispose()


def head(database_url: str) -> str | None:
    return ScriptDirectory.from_config(_config(database_url)).get_current_head()


def pending(database_url: str) -> bool:
    return current(database_url) != head(database_url)


def upgrade(database_url: str) -> None:
    command.upgrade(_config(database_url), "head")


def main(argv: list[str] | None = None, database_url: str | None = None) -> int:
    parser = argparse.ArgumentParser(prog="orders-migrate", description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("upgrade", help="применить все миграции")
    sub.add_parser("status", help="код 1, если есть неприменённые миграции")
    sub.add_parser("current", help="показать текущую ревизию")
    down = sub.add_parser("downgrade", help="вернуть схему к указанной ревизии")
    down.add_argument("revision")
    args = parser.parse_args(argv)

    url = database_url or settings.database_url
    before = current(url)

    if args.action == "upgrade":
        upgrade(url)
    elif args.action == "downgrade":
        command.downgrade(_config(url), args.revision)
    elif args.action == "status":
        target = head(url)
        print(f"Схема: {before or 'нет'}, последняя миграция: {target}")
        return 1 if before != target else 0

    after = current(url)
    if before == after:
        print(f"Схема уже на {after or 'нет'}")
    else:
        print(f"Схема: {before or 'нет'} -> {after or 'нет'}")
    return 0


def run() -> None:  # pragma: no cover - точка входа команды orders-migrate
    sys.exit(main())
