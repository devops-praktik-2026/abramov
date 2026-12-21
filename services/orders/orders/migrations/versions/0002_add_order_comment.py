"""Комментарий к заказу

Идентификатор: 0002
Предыдущая миграция: 0001

Совместимое изменение: столбец необязательный (допускает NULL) и без
значения по умолчанию. Прежние версии сервиса о нём не знают и пишут
заказы без комментария — база подставляет NULL.

Откат (downgrade) удаляет столбец вместе с введёнными комментариями.
Перед откатом сделайте копию базы: см. docs/orders-migrations.md.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("orders") as batch:
        batch.add_column(sa.Column("comment", sa.String(length=200), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("orders") as batch:
        batch.drop_column("comment")
