"""launch_checks

Revision ID: 0006
Revises: 0005
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "launch_checks",
        sa.Column("brand_id", sa.Uuid(), sa.ForeignKey("brands.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("done", sa.JSON(), nullable=False),
    )
    op.create_index("ix_launch_checks_workspace_id", "launch_checks", ["workspace_id"])


def downgrade() -> None:
    op.drop_table("launch_checks")
