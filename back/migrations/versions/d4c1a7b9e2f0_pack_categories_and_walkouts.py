"""pack categories, floors, limits and walkout rules

Revision ID: d4c1a7b9e2f0
Revises: c2b2f0a1d4e5
Create Date: 2026-11-07 23:30:00.000000

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "d4c1a7b9e2f0"
down_revision: str | None = "c2b2f0a1d4e5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "packs",
        sa.Column(
            "category",
            sa.String(length=32),
            server_default="standard",
            nullable=False,
        ),
    )
    op.add_column(
        "packs", sa.Column("min_rarity", sa.String(length=32), nullable=True)
    )
    op.add_column(
        "packs",
        sa.Column(
            "special_names",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.add_column(
        "packs",
        sa.Column("purchase_limit_per_user", sa.Integer(), nullable=True),
    )
    op.add_column(
        "packs",
        sa.Column("purchase_limit_period", sa.String(length=16), nullable=True),
    )
    op.add_column(
        "packs",
        sa.Column("walkout_min_rarity", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "packs",
        sa.Column("walkout_min_overall", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "purchase_limit_period_valid",
        "packs",
        "purchase_limit_period IS NULL OR "
        "purchase_limit_period IN ('daily', 'weekly', 'lifetime')",
    )
    op.add_column(
        "pack_openings",
        sa.Column(
            "result_meta",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )

    op.execute(
        """
        UPDATE packs
        SET category = CASE code
            WHEN 'starter' THEN 'bronze'
            WHEN 'gold' THEN 'gold'
            WHEN 'legend' THEN 'legendary'
            ELSE COALESCE(category, 'standard')
        END
        """
    )


def downgrade() -> None:
    op.drop_column("pack_openings", "result_meta")
    op.drop_constraint(
        "purchase_limit_period_valid", "packs", type_="check"
    )
    op.drop_column("packs", "walkout_min_overall")
    op.drop_column("packs", "walkout_min_rarity")
    op.drop_column("packs", "purchase_limit_period")
    op.drop_column("packs", "purchase_limit_per_user")
    op.drop_column("packs", "special_names")
    op.drop_column("packs", "min_rarity")
    op.drop_column("packs", "category")
