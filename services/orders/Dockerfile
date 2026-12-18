# Сборка образа сервиса заказов.
#
# Два этапа. На первом ставятся зависимости, на втором остаётся только
# результат: ни компилятора, ни исходников зависимостей в итоговом образе нет.
#
# На первом этапе код сервиса не копируется вовсе: список зависимостей
# берётся из pyproject.toml. Поэтому правка кода не трогает слой с
# зависимостями, и пересобирается только последняя строка COPY.
# (В образце со слайда `COPY orders` стоял до `pip install`, и любая правка
# кода переустанавливала все зависимости — проверено сборкой.)

# ---------- этап 1: собираем зависимости ----------
FROM python:3.12-slim AS builder

WORKDIR /build
COPY pyproject.toml ./
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))" > requirements.txt \
    && pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- этап 2: собираем итоговый образ ----------
FROM python:3.12-slim

# Не запускаем приложение от имени администратора.
RUN useradd --create-home --uid 1000 app

COPY --from=builder /install /usr/local

WORKDIR /app
# Каталог приложения принадлежит app: сервис создаёт здесь файл базы
# orders.db. Без этого не-администратор не может стартовать.
RUN chown app:app /app
COPY orders ./orders

USER app
EXPOSE 8000

# Docker сам спрашивает у сервиса, жив ли он: состояние видно в `make ps`.
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["uvicorn", "orders.main:app", "--host", "0.0.0.0", "--port", "8000"]
