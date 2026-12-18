"""Обращение к соседнему сервису клиентов.

Адрес соседа и время ожидания берутся из настроек: локально это
http://localhost:8001, внутри docker compose — http://accounts:8000.
"""

from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as WaitTimeout

import httpx
from fastapi import HTTPException, status

from orders.config import settings

# Ограничение времени httpx не распространяется на поиск имени в DNS: этот
# вызов блокирующий. Когда контейнер accounts остановлен, встроенный DNS
# Docker ищет его имя около восьми секунд. Поэтому весь запрос целиком
# выполняется в отдельном потоке, а ждём мы его не дольше настройки.
_executor = ThreadPoolExecutor(max_workers=16, thread_name_prefix="accounts-client")


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Сервис клиентов не отвечает",
    )


def ensure_account_exists(account_id: int) -> None:
    """Пропускает дальше, только если клиент существует.

    404 — клиента нет. 503 — сосед не ответил за accounts_timeout_seconds
    или недоступен: «я жив, не отвечает он». Любой другой неожиданный ответ
    соседа не проглатывается, а поднимается как ошибка.
    """
    url = f"{settings.accounts_url}/accounts/{account_id}"
    timeout = settings.accounts_timeout_seconds
    future = _executor.submit(httpx.get, url, timeout=timeout)
    try:
        response = future.result(timeout=timeout)
    except WaitTimeout as error:
        raise _unavailable() from error
    except httpx.RequestError as error:
        raise _unavailable() from error
    if response.status_code == status.HTTP_404_NOT_FOUND:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Клиент {account_id} не найден",
        )
    response.raise_for_status()
