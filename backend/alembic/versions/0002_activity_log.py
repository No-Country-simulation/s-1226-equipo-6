"""BE-03: tabla activity_log (registro de actividad, solo inserción).


Revision ID: 0002
Revises: 0001
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
# TODO(equipo): tiene que coincidir con el `revision` real de la migración 0001 de BE-02.
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Crea activity_log con sus CHECK, FK e índices."""
    op.create_table(
        "activity_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("building_id", sa.Uuid(), nullable=False),
        sa.Column("actor_type", sa.String(length=20), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("unit_id", sa.Uuid(), nullable=True),
        sa.Column("entity_type", sa.String(length=30), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("from_status", sa.String(length=30), nullable=True),
        sa.Column("to_status", sa.String(length=30), nullable=True),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("clock_timestamp()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "actor_type IN ('user', 'system')",
            name=op.f("ck_activity_log_actor_type_valid"),
        ),
        sa.CheckConstraint(
            "(actor_type = 'system') = (actor_user_id IS NULL)",
            name=op.f("ck_activity_log_actor_user_matches_type"),
        ),
        sa.CheckConstraint(
            "entity_type IN ('package', 'visit', 'visitor', 'service_request', 'reservation')",
            name=op.f("ck_activity_log_entity_type_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["building_id"],
            ["buildings.id"],
            name=op.f("fk_activity_log_building_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name=op.f("fk_activity_log_actor_user_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["unit_id"],
            ["units.id"],
            name=op.f("fk_activity_log_unit_id"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_activity_log")),
    )
    op.create_index(
        op.f("ix_activity_log_building_id"), "activity_log", ["building_id"], unique=False
    )
    op.create_index(
        "ix_activity_log_building_id_created_at",
        "activity_log",
        ["building_id", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "ix_activity_log_unit_id_created_at",
        "activity_log",
        ["unit_id", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "ix_activity_log_entity", "activity_log", ["entity_type", "entity_id"], unique=False
    )


def downgrade() -> None:
    """Borra activity_log y sus índices."""
    op.drop_index("ix_activity_log_entity", table_name="activity_log")
    op.drop_index("ix_activity_log_unit_id_created_at", table_name="activity_log")
    op.drop_index("ix_activity_log_building_id_created_at", table_name="activity_log")
    op.drop_index(op.f("ix_activity_log_building_id"), table_name="activity_log")
    op.drop_table("activity_log")
