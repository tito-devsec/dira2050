"""qa_logs.channel: where a Dira AI question came from (whatsapp or the website chat)

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-24 23:40:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0002'
down_revision: str | None = '0001'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table('qa_logs', schema=None) as batch_op:
        batch_op.add_column(sa.Column('channel', sa.String(length=12), server_default='whatsapp', nullable=False))


def downgrade() -> None:
    with op.batch_alter_table('qa_logs', schema=None) as batch_op:
        batch_op.drop_column('channel')
