"""Описание того, что сервис заказов принимает и что отдаёт.

Ограничения полей совпадают с docs/orders-api.md.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OrderCreate(BaseModel):
    """Данные для создания заказа."""

    account_id: int = Field(gt=0, examples=[1])
    item: str = Field(min_length=1, max_length=100, examples=["Кофемолка"])
    quantity: int = Field(ge=1, examples=[2])
    comment: str | None = Field(default=None, max_length=200, examples=["Оставить у двери"])


class OrderRead(BaseModel):
    """Карточка заказа, которую сервис отдаёт наружу."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    account_id: int
    item: str
    quantity: int
    comment: str | None
    created_at: datetime


class HealthRead(BaseModel):
    """Ответ служебной проверки «жив ли сервис»."""

    status: str
    service: str
    version: str = Field(examples=["0.1.0"])
