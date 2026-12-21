"""Точка входа сервиса заказов.

Запуск вручную:
    uvicorn orders.main:app --reload --port 8002

Документация по адресам, которые сервис понимает: http://localhost:8002/docs
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import version

from fastapi import FastAPI

from orders.api import router
from orders.config import settings
from orders.db import Base, engine
from orders.schemas import HealthRead

# Номер берётся из установленного пакета (поле version в pyproject.toml).
# Так /health показывает версию, которая на самом деле запущена.
PACKAGE_VERSION = version("orders")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Таблицы создаются при старте, если их ещё нет. Миграции для заказов
    # появятся вместе с первым изменением структуры (карточка 4.4).
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Сервис заказов",
    description="Создание заказов для существующих клиентов. Договорённость: docs/orders-api.md",
    version=PACKAGE_VERSION,
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/health", response_model=HealthRead, tags=["Служебное"], summary="Жив ли сервис")
def health() -> HealthRead:
    return HealthRead(status="ok", service=settings.service_name, version=PACKAGE_VERSION)
