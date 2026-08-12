"""add idea to projects

Revision ID: 6682dab73c70
Revises: df0868b4e872
Create Date: 2026-08-12 18:13:12.801762

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # noqa: F401  # resolves AutoString in generated columns


# revision identifiers, used by Alembic.
revision: str = '6682dab73c70'
down_revision: Union[str, Sequence[str], None] = 'df0868b4e872'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "projects",
        sa.Column(
            "idea",
            sqlmodel.sql.sqltypes.AutoString(length=10000),
            nullable=False,
            server_default="",
        ),
    )
    # Backfill rows created before this column existed: their sidebar title was
    # derived from the original idea, so it is the closest stored representation.
    op.execute("UPDATE projects SET idea = title WHERE idea = ''")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("projects", "idea")
