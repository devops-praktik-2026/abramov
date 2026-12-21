"""Подготовка окружения для миграций сервиса заказов.

Запускается командой orders-migrate (orders/migrate.py), которая передаёт
адрес базы в настройках alembic.
"""

from alembic import context
from sqlalchemy import engine_from_config, pool

from orders import models  # noqa: F401  нужен, чтобы таблицы попали в Base.metadata
from orders.db import Base

config = context.config
target_metadata = Base.metadata


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        # SQLite не умеет удалять столбцы на месте: пакетный режим
        # пересоздаёт таблицу с сохранением данных.
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
