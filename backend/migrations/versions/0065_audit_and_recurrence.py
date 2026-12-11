"""Make audit history reliable and add semantic recurrence settings.

Revision ID: 0065
Revises: 0064
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0065"
down_revision: str | None = "0064"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Do not rebuild the parent table: populated work_item_events and attachments
    # must remain linked even on connections enforcing SQLite foreign keys.
    op.execute(
        "ALTER TABLE work_items ADD COLUMN recurrence_interval INTEGER "
        "CONSTRAINT ck_work_items_recurrence_interval CHECK (recurrence_interval IS NULL OR "
        "(recurrence_interval >= 1 AND recurrence_interval <= 3650))"
    )
    op.execute(
        "ALTER TABLE work_items ADD COLUMN recurrence_unit VARCHAR(20) "
        "CONSTRAINT ck_work_items_recurrence_unit CHECK "
        "(recurrence_unit IS NULL OR recurrence_unit IN ('days', 'weeks', 'months', 'years')) "
        "CONSTRAINT ck_work_items_recurrence_pair CHECK "
        "((recurrence_interval IS NULL) = (recurrence_unit IS NULL))"
    )
    op.execute(
        "ALTER TABLE work_items ADD COLUMN recurrence_basis VARCHAR(20) "
        "NOT NULL DEFAULT 'completion' CONSTRAINT ck_work_items_recurrence_basis "
        "CHECK (recurrence_basis IN ('completion', 'scheduled'))"
    )

    # Keep every existing plan and its history. Ambiguous day intervals remain days;
    # calendar intervals divisible by twelve can be represented exactly as years.
    op.execute(
        sa.text(
            """
            UPDATE work_items
               SET recurrence_interval = recurrence_days,
                   recurrence_unit = 'days'
             WHERE recurrence_mode = 'interval'
               AND recurrence_days IS NOT NULL
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE work_items
               SET recurrence_interval = CASE
                       WHEN calendar_months % 12 = 0 THEN calendar_months / 12
                       ELSE calendar_months
                   END,
                   recurrence_unit = CASE
                       WHEN calendar_months % 12 = 0 THEN 'years'
                       ELSE 'months'
                   END
             WHERE recurrence_mode = 'calendar'
               AND calendar_months IS NOT NULL
            """
        )
    )

    op.add_column("audit_events", sa.Column("actor", sa.String(length=100), nullable=True))
    op.add_column("audit_events", sa.Column("source", sa.String(length=30), nullable=True))
    op.create_index("ix_audit_events_actor", "audit_events", ["actor"])
    op.create_index("ix_audit_events_source", "audit_events", ["source"])

    # ORM guards are useful, but these triggers also protect immutable history from
    # direct SQL and accidental maintenance scripts.
    op.execute(
        """
        CREATE TRIGGER IF NOT EXISTS trg_audit_events_no_update
        BEFORE UPDATE ON audit_events
        BEGIN
            SELECT RAISE(ABORT, 'Audit-Ereignisse sind unveraenderlich');
        END
        """
    )
    op.execute(
        """
        CREATE TRIGGER IF NOT EXISTS trg_audit_events_no_delete
        BEFORE DELETE ON audit_events
        BEGIN
            SELECT RAISE(ABORT, 'Audit-Ereignisse sind unveraenderlich');
        END
        """
    )
    op.execute(
        """
        CREATE TRIGGER IF NOT EXISTS trg_audit_events_no_replace
        BEFORE INSERT ON audit_events
        WHEN EXISTS (SELECT 1 FROM audit_events WHERE id = NEW.id)
        BEGIN
            SELECT RAISE(ABORT, 'Audit-Ereignisse sind unveraenderlich');
        END
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_audit_events_no_replace")
    op.execute("DROP TRIGGER IF EXISTS trg_audit_events_no_delete")
    op.execute("DROP TRIGGER IF EXISTS trg_audit_events_no_update")
    op.drop_index("ix_audit_events_source", table_name="audit_events")
    op.drop_index("ix_audit_events_actor", table_name="audit_events")
    with op.batch_alter_table("audit_events") as batch:
        batch.drop_column("source")
        batch.drop_column("actor")

    # Version 1.12.0 cannot represent recurring tasks. Preserve the tasks and all
    # history while clearing only their unsupported recurrence configuration.
    op.execute(
        sa.text(
            """
            UPDATE work_items
               SET recurrence_days = NULL,
                   recurrence_mode = 'none',
                   calendar_months = NULL,
                   calendar_day = NULL,
                   calendar_month = NULL,
                   calendar_last_day = 0
             WHERE item_type = 'task' AND recurrence_mode != 'none'
            """
        )
    )
    # SQLite 3.35+ supports removing these columns with the inline constraints.
    op.execute("ALTER TABLE work_items DROP COLUMN recurrence_basis")
    op.execute("ALTER TABLE work_items DROP COLUMN recurrence_unit")
    op.execute("ALTER TABLE work_items DROP COLUMN recurrence_interval")
