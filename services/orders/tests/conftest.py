"""Общая подготовка для тестов сервиса заказов.

Каждый тест получает свою пустую базу данных в оперативной памяти.
Так тесты не зависят друг от друга и не требуют запущенного PostgreSQL.
"""

import time
from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from orders.db import Base, get_session
from orders.main import app


@pytest.fixture()
def client() -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_session() -> Iterator[Session]:
        with TestSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


@pytest.fixture()
def order_payload() -> dict:
    return {"account_id": 1, "item": "Кофемолка", "quantity": 2}


class FakeAccountsService:
    """Подмена сервиса клиентов: тестам не нужен настоящий сосед по сети.

    known_ids — номера клиентов, которые «существуют».
    down — сосед не отвечает (как при обрыве сети или таймауте).
    status_code — принудительный код ответа, например 500.
    delay — сколько секунд сосед «думает» перед ответом. Так ведёт себя
    поиск имени остановленного контейнера в DNS Docker: около 8 секунд,
    и ограничение времени httpx на это не распространяется.
    """

    def __init__(self) -> None:
        self.known_ids: set[int] = {1, 2}
        self.down = False
        self.status_code: int | None = None
        self.delay = 0.0
        self.calls: list[dict] = []

    def get(self, url: str, **kwargs) -> httpx.Response:
        self.calls.append({"url": url, **kwargs})
        request = httpx.Request("GET", url)
        if self.delay:
            time.sleep(self.delay)
        if self.down:
            raise httpx.ConnectTimeout("сервис клиентов не ответил", request=request)
        if self.status_code is not None:
            return httpx.Response(self.status_code, request=request)
        account_id = int(url.rstrip("/").rsplit("/", 1)[-1])
        if account_id in self.known_ids:
            return httpx.Response(200, json={"id": account_id}, request=request)
        return httpx.Response(404, json={"detail": "not found"}, request=request)


@pytest.fixture(autouse=True)
def accounts_service(monkeypatch) -> FakeAccountsService:
    fake = FakeAccountsService()
    monkeypatch.setattr(httpx, "get", fake.get)
    return fake
