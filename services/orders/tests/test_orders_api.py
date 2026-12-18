"""Тесты запросов к сервису заказов.

Поведение, которое здесь проверяется, записано в docs/orders-api.md.
"""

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
