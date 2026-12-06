"""Add the optional multicolor flag to existing filament inventories."""

import sqlalchemy as sa
from alembic import op

revision = "0064"
down_revision = "0063"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "filament_spools",
        sa.Column("multicolor", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade():
    with op.batch_alter_table("filament_spools") as batch:
        batch.drop_column("multicolor")
