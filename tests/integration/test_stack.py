"""Проверка связки двух сервисов, поднятых в контейнерах.

Запуск:
    make up
    make test-stack

Тест ходит к настоящим сервисам по сети: создаёт клиента в сервисе клиентов,
заказ ему в сервисе заказов и проверяет ответы. Последний тест гасит сервис
клиентов и проверяет, что сервис заказов отвечает 503, а не висит.

Если система не поднята, тесты пропускаются. В автоматических проверках
задана переменная STACK_REQUIRED=1, и пропуск превращается в ошибку.
"""

import os
import subprocess
import time
import uuid

import httpx
import pytest

ACCOUNTS = os.environ.get("ACCOUNTS_BASE_URL", "http://localhost:8001")
ORDERS = os.environ.get("ORDERS_BASE_URL", "http://localhost:8002")
COMPOSE = ["docker", "compose"]

# Предел из карточки 2.4: ответ 503 не дольше трёх секунд.
NEIGHBOUR_DOWN_LIMIT_SECONDS = 3.0


def _stack_is_up() -> bool:
    try:
        return all(
            httpx.get(f"{base}/health", timeout=2).status_code == 200 for base in (ACCOUNTS, ORDERS)
        )
    except httpx.HTTPError:
        return False


@pytest.fixture(scope="module", autouse=True)
def stack() -> None:
    if not _stack_is_up():
        message = "Система не поднята: выполните make up"
        if os.environ.get("STACK_REQUIRED") == "1":
            pytest.fail(message)
        pytest.skip(message)


@pytest.fixture()
def account() -> dict:
    payload = {"name": "Связка", "email": f"stack-{uuid.uuid4().hex[:8]}@example.com"}
    response = httpx.post(f"{ACCOUNTS}/accounts", json=payload, timeout=5)
    assert response.status_code == 201
    return response.json()


def _wait_healthy(base: str, seconds: float = 60) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{base}/health", timeout=2).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    raise AssertionError(f"{base} не поднялся за {seconds} с")


def test_order_for_existing_account_is_created(account):
    payload = {"account_id": account["id"], "item": "Кофемолка", "quantity": 2}

    response = httpx.post(f"{ORDERS}/orders", json=payload, timeout=10)

    assert response.status_code == 201
    order = response.json()
    assert order["account_id"] == account["id"]
    listed = httpx.get(f"{ORDERS}/orders", params={"account_id": account["id"]}, timeout=5).json()
    assert [item["id"] for item in listed] == [order["id"]]


def test_order_for_missing_account_returns_404():
    payload = {"account_id": 999_999, "item": "Кофемолка", "quantity": 1}

    response = httpx.post(f"{ORDERS}/orders", json=payload, timeout=10)

    assert response.status_code == 404


def test_stopped_accounts_service_gives_fast_503(account):
    payload = {"account_id": account["id"], "item": "Кофемолка", "quantity": 1}
    subprocess.run([*COMPOSE, "stop", "accounts"], check=True, capture_output=True)
    try:
        started = time.monotonic()
        response = httpx.post(f"{ORDERS}/orders", json=payload, timeout=30)
        elapsed = time.monotonic() - started
    finally:
        subprocess.run([*COMPOSE, "start", "accounts"], check=True, capture_output=True)
        _wait_healthy(ACCOUNTS)

    assert response.status_code == 503
    assert elapsed < NEIGHBOUR_DOWN_LIMIT_SECONDS, f"503 пришёл через {elapsed:.1f} с"
