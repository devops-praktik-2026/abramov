"""Обращение к соседнему сервису клиентов.

Адрес соседа и время ожидания берутся из настроек: локально это
http://localhost:8001, внутри docker compose — http://accounts:8000.
"""

import httpx
from fastapi import HTTPException, status

from orders.config import settings


def ensure_account_exists(account_id: int) -> None:
    """Пропускает дальше, только если клиент существует.

    404 — клиента нет. 503 — сосед не ответил вовремя или недоступен:
    «я жив, не отвечает он». Любой другой неожиданный ответ соседа не
    проглатывается, а поднимается как ошибка.
    """
    url = f"{settings.accounts_url}/accounts/{account_id}"
    try:
        response = httpx.get(url, timeout=settings.accounts_timeout_seconds)
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Сервис клиентов не отвечает",
        ) from error
    if response.status_code == status.HTTP_404_NOT_FOUND:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Клиент {account_id} не найден",
        )
    response.raise_for_status()
