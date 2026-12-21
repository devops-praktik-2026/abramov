"""Таблицы базы данных."""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from orders.db import Base


class Order(Base):
    """Заказ клиента."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Клиент живёт в другом сервисе и другой базе, поэтому внешнего ключа нет:
    # существование клиента проверяется запросом к сервису клиентов.
    account_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    item: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    # Появился в 0.3.0 (миграция 0002). Необязательный: прежние версии
    # сервиса о нём не знают, и для их заказов здесь NULL.
    comment: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover - только для отладки
        return f"<Order id={self.id} account_id={self.account_id}>"
