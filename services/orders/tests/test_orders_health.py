"""Служебная проверка «жив ли сервис».

Кроме состояния, ответ сообщает номер установленного пакета. По нему после
выкатки видно, какая версия на самом деле работает на сервере.
"""

from importlib.metadata import version

from fastapi.testclient import TestClient

from orders.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "orders"


def test_health_reports_installed_package_version():
    response = client.get("/health")

    assert response.json()["version"] == version("orders")


def test_api_docs_show_package_version():
    # Номер в описании API берётся из того же пакета, а не записан руками.
    assert app.version == version("orders")
