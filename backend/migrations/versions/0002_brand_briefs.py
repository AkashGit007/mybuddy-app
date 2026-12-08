"""brand_briefs

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "brand_briefs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id",
            sa.Uuid(),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "brand_id",
            sa.Uuid(),
            sa.ForeignKey("brands.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("product_category", sa.String(40), nullable=False),
        sa.Column("audience_gender", sa.String(20), nullable=False),
        sa.Column("audience_age_min", sa.Integer(), nullable=False),
        sa.Column("audience_age_max", sa.Integer(), nullable=False),
        sa.Column("audience_region", sa.String(120), nullable=False),
        sa.Column("price_tier", sa.String(20), nullable=False),
        sa.Column("budget_minor", sa.BigInteger(), nullable=False),
        sa.Column("budget_currency", sa.String(3), nullable=False),
        sa.Column("launch_target", sa.String(30), nullable=False),
        sa.Column("style_keywords", sa.JSON(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_brand_briefs_workspace_id", "brand_briefs", ["workspace_id"])
    op.create_index("ix_brand_briefs_brand_id", "brand_briefs", ["brand_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_brand_briefs_brand_id", table_name="brand_briefs")
    op.drop_index("ix_brand_briefs_workspace_id", table_name="brand_briefs")
    op.drop_table("brand_briefs")
