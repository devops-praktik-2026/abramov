"""Точка входа сервиса заказов.

Запуск вручную:
    uvicorn orders.main:app --reload --port 8002

Документация по адресам, которые сервис понимает: http://localhost:8002/docs

Таблицы сервис сам не создаёт: структуру базы задают миграции, и они
применяются до запуска кода командой `orders-migrate upgrade`
(make migrate-orders, CMD образа Docker, сценарий Ansible).
"""

from importlib.metadata import version

from fastapi import FastAPI

from orders.api import router
from orders.config import settings
from orders.schemas import HealthRead

# Номер берётся из установленного пакета (поле version в pyproject.toml).
# Так /health показывает версию, которая на самом деле запущена.
PACKAGE_VERSION = version("orders")


app = FastAPI(
    title="Сервис заказов",
    description="Создание заказов для существующих клиентов. Договорённость: docs/orders-api.md",
    version=PACKAGE_VERSION,
)

app.include_router(router)


@app.get("/health", response_model=HealthRead, tags=["Служебное"], summary="Жив ли сервис")
def health() -> HealthRead:
    return HealthRead(status="ok", service=settings.service_name, version=PACKAGE_VERSION)
