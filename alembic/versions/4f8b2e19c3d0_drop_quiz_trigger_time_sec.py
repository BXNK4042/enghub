"""drop redundant quiz trigger_time_sec column

Revision ID: 4f8b2e19c3d0
Revises: 26e6a3548147
Create Date: 2026-12-27 21:15:00.000000
"""

from collections.abc import Sequence
from typing import Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4f8b2e19c3d0"
down_revision: Union[str, Sequence[str], None] = "26e6a3548147"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("quizzes", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_quizzes_trigger_time_sec"))
        batch_op.drop_column("trigger_time_sec")
        batch_op.create_index(
            batch_op.f("ix_quizzes_source_start_sec"),
            ["source_start_sec"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("quizzes", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_quizzes_source_start_sec"))
        batch_op.add_column(
            sa.Column("trigger_time_sec", sa.Integer(), nullable=False, server_default="0")
        )
        batch_op.create_index(
            batch_op.f("ix_quizzes_trigger_time_sec"),
            ["trigger_time_sec"],
            unique=False,
        )
    op.execute("UPDATE quizzes SET trigger_time_sec = source_start_sec")
