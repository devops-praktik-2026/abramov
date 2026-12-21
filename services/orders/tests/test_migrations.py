"""Миграции структуры базы сервиса заказов.

Каждый тест работает со своим файлом SQLite во временной папке: миграции
применяются к настоящей базе, а не к описанию таблиц в памяти.
"""

import sqlite3
from pathlib import Path

import pytest

from orders.migrate import main, pending, upgrade

# Так выглядела таблица, которую создавали версии 0.1.0 и 0.2.0
# (Base.metadata.create_all при старте), — до появления миграций.
OLD_SCHEMA = """
CREATE TABLE orders (
    id INTEGER NOT NULL PRIMARY KEY,
    account_id INTEGER NOT NULL,
    item VARCHAR(100) NOT NULL,
    quantity INTEGER NOT NULL,
    created_at DATETIME DEFAULT (CURRENT_TIMESTAMP) NOT NULL
);
CREATE INDEX ix_orders_account_id ON orders (account_id);
"""


@pytest.fixture()
def db_file(tmp_path: Path) -> Path:
    return tmp_path / "orders.db"


def url(path: Path) -> str:
    return f"sqlite:///{path.as_posix()}"


def columns(path: Path) -> list[str]:
    with sqlite3.connect(path) as conn:
        return [row[1] for row in conn.execute("PRAGMA table_info(orders)")]


def revision(path: Path) -> str:
    with sqlite3.connect(path) as conn:
        return conn.execute("SELECT version_num FROM alembic_version").fetchone()[0]


def test_upgrade_creates_schema_on_empty_database(db_file):
    upgrade(url(db_file))

    assert "comment" in columns(db_file)
    assert revision(db_file) == "0002"


def test_upgrade_keeps_data_created_by_old_version(db_file):
    with sqlite3.connect(db_file) as conn:
        conn.executescript(OLD_SCHEMA)
        conn.execute("INSERT INTO orders (account_id, item, quantity) VALUES (1, 'Чайник', 2)")

    upgrade(url(db_file))

    with sqlite3.connect(db_file) as conn:
        rows = conn.execute("SELECT account_id, item, quantity, comment FROM orders").fetchall()
    assert rows == [(1, "Чайник", 2, None)]


def test_old_code_can_still_write_to_new_schema(db_file):
    # Прежняя версия не знает о новом поле и вставляет заказ без него.
    upgrade(url(db_file))

    with sqlite3.connect(db_file) as conn:
        conn.execute("INSERT INTO orders (account_id, item, quantity) VALUES (2, 'Кружка', 1)")
        row = conn.execute("SELECT item, comment FROM orders").fetchone()

    assert row == ("Кружка", None)


def test_downgrade_removes_column_and_keeps_orders(db_file):
    upgrade(url(db_file))
    with sqlite3.connect(db_file) as conn:
        conn.execute(
            "INSERT INTO orders (account_id, item, quantity, comment) VALUES (1, 'Лампа', 1, 'к двери')"
        )

    main(["downgrade", "0001"], database_url=url(db_file))

    assert "comment" not in columns(db_file)
    with sqlite3.connect(db_file) as conn:
        assert conn.execute("SELECT item FROM orders").fetchall() == [("Лампа",)]


def test_pending_tells_whether_upgrade_is_needed(db_file):
    assert pending(url(db_file)) is True
    upgrade(url(db_file))
    assert pending(url(db_file)) is False


def test_command_reports_what_it_changed(db_file, capsys):
    main(["upgrade"], database_url=url(db_file))
    assert "нет -> 0002" in capsys.readouterr().out

    main(["upgrade"], database_url=url(db_file))
    assert "уже на 0002" in capsys.readouterr().out


def test_status_command_exit_code(db_file):
    # Код выхода 1 — есть неприменённые миграции, 0 — схема актуальна.
    assert main(["status"], database_url=url(db_file)) == 1
    upgrade(url(db_file))
    assert main(["status"], database_url=url(db_file)) == 0


def test_unknown_command_is_rejected(db_file):
    with pytest.raises(SystemExit):
        main(["drop-everything"], database_url=url(db_file))
