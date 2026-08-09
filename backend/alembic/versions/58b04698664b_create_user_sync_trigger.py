"""create user sync trigger

Revision ID: 58b04698664b
Revises: 73ad329c0be6
Create Date: 2026-08-08 14:21:17.742114

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # noqa: F401  # resolves AutoString in generated columns


# revision identifiers, used by Alembic.
revision: str = '58b04698664b'
down_revision: Union[str, Sequence[str], None] = '73ad329c0be6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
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

    op.execute("""
    CREATE TRIGGER on_auth_user_created
        AFTER INSERT ON auth.users
        FOR EACH ROW EXECUTE PROCEDURE public.sync_user_profile();
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;")
    op.execute("DROP FUNCTION IF EXISTS public.sync_user_profile();")
