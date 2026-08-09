"""remove avatar_url from users

Revision ID: df0868b4e872
Revises: 58b04698664b
Create Date: 2026-08-08 16:45:37.849308

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # noqa: F401  # resolves AutoString in generated columns


# revision identifiers, used by Alembic.
revision: str = 'df0868b4e872'
down_revision: Union[str, Sequence[str], None] = '58b04698664b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema.

    Order matters: the sync_user_profile trigger inserts avatar_url, so the
    function must be replaced BEFORE the column is dropped, otherwise new
    signups fail at runtime.
    """
    op.execute("""
    CREATE OR REPLACE FUNCTION public.sync_user_profile()
    RETURNS TRIGGER AS $$
    BEGIN
        INSERT INTO public.users (id, full_name, created_at, updated_at)
        VALUES (
            NEW.id,
            COALESCE(
                NEW.raw_user_meta_data->>'full_name',
                NEW.raw_user_meta_data->>'name',
                SPLIT_PART(NEW.email, '@', 1)
            ),
            NOW(),
            NOW()
        )
        ON CONFLICT (id) DO NOTHING;

        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql SECURITY DEFINER;
    """)

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('avatar_url')


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('avatar_url', sa.VARCHAR(), autoincrement=False, nullable=True))

    op.execute("""
    CREATE OR REPLACE FUNCTION public.sync_user_profile()
    RETURNS TRIGGER AS $$
    BEGIN
        INSERT INTO public.users (id, full_name, avatar_url, created_at, updated_at)
        VALUES (
            NEW.id,
            COALESCE(
                NEW.raw_user_meta_data->>'full_name',
                NEW.raw_user_meta_data->>'name',
                SPLIT_PART(NEW.email, '@', 1)
            ),
            NEW.raw_user_meta_data->>'avatar_url',
            NOW(),
            NOW()
        )
        ON CONFLICT (id) DO NOTHING;

        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql SECURITY DEFINER;
    """)
