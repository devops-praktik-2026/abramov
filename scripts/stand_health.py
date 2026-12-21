"""Проверка обоих серверов учебного стенда: make stand-health.

Спрашивает /health каждого сервера через опубликованные порты (8101, 8102,
их задаёт infra/terraform) и печатает состояние и номер работающей версии.
Код выхода 1, если хотя бы один сервер не ответил status=ok.
"""

import json
import sys
import urllib.request

SERVERS = {"server-1": 8101, "server-2": 8102}


def check(port: int) -> tuple[bool, str]:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as response:
            body = json.load(response)
    except Exception as error:  # noqa: BLE001 - любая ошибка означает «не отвечает»
        return False, f"НЕ ОТВЕЧАЕТ ({type(error).__name__}: {error})"
    ok = body.get("status") == "ok"
    return ok, f"{body.get('status')}, версия {body.get('version', '?')}"


def main() -> int:
    all_ok = True
    for name, port in SERVERS.items():
        ok, text = check(port)
        all_ok &= ok
        print(f"{name} (127.0.0.1:{port}): {text}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
