"""Тесты запросов к сервису заказов.

Поведение, которое здесь проверяется, записано в docs/orders-api.md.
"""

import time

import httpx
import pytest


def test_create_order_returns_201(client, order_payload):
    response = client.post("/orders", json=order_payload)

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["account_id"] == order_payload["account_id"]
    assert body["item"] == order_payload["item"]
    assert body["quantity"] == order_payload["quantity"]
    assert body["created_at"]


def test_created_orders_get_different_numbers(client, order_payload):
    first = client.post("/orders", json=order_payload).json()
    second = client.post("/orders", json=order_payload).json()

    assert first["id"] != second["id"]


@pytest.mark.parametrize(
    ("broken_field", "field_name"),
    [
        ({"quantity": 0}, "quantity"),
        ({"quantity": -5}, "quantity"),
        ({"item": ""}, "item"),
        ({"item": "x" * 101}, "item"),
        ({"account_id": 0}, "account_id"),
        ({"quantity": "много"}, "quantity"),
    ],
)
def test_invalid_payload_returns_422(client, order_payload, broken_field, field_name):
    payload = order_payload | broken_field

    response = client.post("/orders", json=payload)

    assert response.status_code == 422
    assert field_name in str(response.json()["detail"])


@pytest.mark.parametrize("missing_field", ["account_id", "item", "quantity"])
def test_missing_field_returns_422(client, order_payload, missing_field):
    payload = {key: value for key, value in order_payload.items() if key != missing_field}

    response = client.post("/orders", json=payload)

    assert response.status_code == 422
    assert missing_field in str(response.json()["detail"])


def test_read_created_order(client, order_payload):
    created = client.post("/orders", json=order_payload).json()

    response = client.get(f"/orders/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_read_missing_order_returns_404_with_number(client):
    response = client.get("/orders/99999")

    assert response.status_code == 404
    assert "99999" in response.json()["detail"]
    assert "не найден" in response.json()["detail"]


def test_read_order_with_non_numeric_id_returns_422(client):
    response = client.get("/orders/abc")

    assert response.status_code == 422


def test_list_returns_only_orders_of_that_account(client, order_payload):
    for account_id in (1, 2, 1):
        client.post("/orders", json=order_payload | {"account_id": account_id})

    response = client.get("/orders", params={"account_id": 1})

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert {order["account_id"] for order in body} == {1}


def test_list_for_account_without_orders_is_empty(client, order_payload):
    client.post("/orders", json=order_payload | {"account_id": 2})

    response = client.get("/orders", params={"account_id": 1})

    assert response.status_code == 200
    assert response.json() == []


def test_list_is_ordered_from_old_to_new(client, order_payload):
    for item in ("Первый", "Второй", "Третий"):
        client.post("/orders", json=order_payload | {"item": item})

    response = client.get("/orders", params={"account_id": 1})

    assert [order["item"] for order in response.json()] == ["Первый", "Второй", "Третий"]


def test_list_supports_limit_and_offset(client, order_payload):
    for number in range(5):
        client.post("/orders", json=order_payload | {"item": f"Товар {number}"})

    response = client.get("/orders", params={"account_id": 1, "limit": 2, "offset": 1})

    assert [order["item"] for order in response.json()] == ["Товар 1", "Товар 2"]


def test_list_reports_total_count_of_account_orders(client, order_payload):
    # Страница короче полного списка: сколько всего заказов, видно по заголовку.
    for number in range(5):
        client.post("/orders", json=order_payload | {"item": f"Товар {number}"})
    client.post("/orders", json=order_payload | {"account_id": 2})

    response = client.get("/orders", params={"account_id": 1, "limit": 2})

    assert len(response.json()) == 2
    assert response.headers["X-Total-Count"] == "5"


def test_list_total_count_is_zero_without_orders(client):
    response = client.get("/orders", params={"account_id": 1})

    assert response.headers["X-Total-Count"] == "0"


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"account_id": 0},
        {"account_id": 1, "limit": 0},
        {"account_id": 1, "limit": 201},
        {"account_id": 1, "offset": -1},
    ],
)
def test_list_with_bad_params_returns_422(client, params):
    response = client.get("/orders", params=params)

    assert response.status_code == 422


def test_create_order_for_missing_account_returns_404(client, order_payload):
    response = client.post("/orders", json=order_payload | {"account_id": 999})

    assert response.status_code == 404
    assert "999" in response.json()["detail"]
    assert client.get("/orders", params={"account_id": 999}).json() == []


def test_create_order_asks_accounts_service_from_settings(
    client, order_payload, accounts_service, monkeypatch
):
    from orders.config import settings

    monkeypatch.setattr(settings, "accounts_url", "http://accounts.test:9999")
    monkeypatch.setattr(settings, "accounts_timeout_seconds", 1.5)

    client.post("/orders", json=order_payload)

    assert accounts_service.calls[-1]["url"] == "http://accounts.test:9999/accounts/1"
    assert accounts_service.calls[-1]["timeout"] == 1.5


def test_invalid_payload_does_not_call_accounts_service(client, order_payload, accounts_service):
    client.post("/orders", json=order_payload | {"quantity": 0})

    assert accounts_service.calls == []


def test_create_order_when_accounts_service_is_down_returns_503(
    client, order_payload, accounts_service
):
    accounts_service.down = True

    response = client.post("/orders", json=order_payload)

    assert response.status_code == 503
    assert client.get("/orders", params={"account_id": 1}).json() == []


def test_unexpected_accounts_answer_is_not_swallowed(client, order_payload, accounts_service):
    accounts_service.status_code = 500

    with pytest.raises(httpx.HTTPStatusError):
        client.post("/orders", json=order_payload)


def test_hanging_accounts_service_gives_503_within_timeout(
    client, order_payload, accounts_service, monkeypatch
):
    from orders.config import settings

    monkeypatch.setattr(settings, "accounts_timeout_seconds", 0.3)
    accounts_service.delay = 2.0

    started = time.monotonic()
    response = client.post("/orders", json=order_payload)
    elapsed = time.monotonic() - started

    assert response.status_code == 503
    assert elapsed < 1.0
    assert response.json()["detail"] == "Сервис клиентов не отвечает"


def test_create_order_with_comment(client, order_payload):
    response = client.post("/orders", json=order_payload | {"comment": "Оставить у двери"})

    assert response.status_code == 201
    assert response.json()["comment"] == "Оставить у двери"


def test_comment_is_optional(client, order_payload):
    response = client.post("/orders", json=order_payload)

    assert response.json()["comment"] is None


def test_comment_longer_than_200_is_rejected(client, order_payload):
    response = client.post("/orders", json=order_payload | {"comment": "я" * 201})

    assert response.status_code == 422
