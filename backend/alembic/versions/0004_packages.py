"""BE-08: tabla packages (módulo piloto de paquetes).

Revision ID: 0004
Revises: 0003
Create Date: 2027-01-01

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Crea packages con sus constraints e índices (docs/03-modelo-datos.md)."""
    op.create_table(
        "packages",
        sa.Column("unit_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_user_id", sa.Uuid(), nullable=True),
        sa.Column("carrier", sa.String(length=80), nullable=True),
        sa.Column("tracking_code", sa.String(length=80), nullable=True),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("received_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("picked_up_by", sa.String(length=120), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("returned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("building_id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "status <> 'delivered' OR (picked_up_by IS NOT NULL AND delivered_at IS NOT NULL"
            " AND delivered_by_user_id IS NOT NULL)",
            name=op.f("ck_packages_delivered_has_pickup"),
        ),
        sa.CheckConstraint(
            "status <> 'returned' OR returned_at IS NOT NULL",
            name=op.f("ck_packages_returned_has_date"),
        ),
        sa.CheckConstraint(
            "status IN ('received', 'notified', 'delivered', 'returned')",
            name=op.f("ck_packages_status_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["building_id"],
            ["buildings.id"],
            name=op.f("fk_packages_building_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["delivered_by_user_id"],
            ["users.id"],
            name=op.f("fk_packages_delivered_by_user_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["received_by_user_id"],
            ["users.id"],
            name=op.f("fk_packages_received_by_user_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["recipient_user_id"],
            ["users.id"],
            name=op.f("fk_packages_recipient_user_id"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["unit_id"], ["units.id"], name=op.f("fk_packages_unit_id"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_packages")),
    )
    op.create_index(op.f("ix_packages_building_id"), "packages", ["building_id"], unique=False)
    op.create_index(
        "ix_packages_building_id_status", "packages", ["building_id", "status"], unique=False
    )
    op.create_index(
        "ix_packages_status_notified_at", "packages", ["status", "notified_at"], unique=False
    )
    op.create_index(
        "ix_packages_unit_id_created_at",
        "packages",
        ["unit_id", sa.literal_column("created_at DESC")],
        unique=False,
    )


def downgrade() -> None:
    """Borra packages y sus índices."""
    op.drop_index("ix_packages_unit_id_created_at", table_name="packages")
    op.drop_index("ix_packages_status_notified_at", table_name="packages")
    op.drop_index("ix_packages_building_id_status", table_name="packages")
    op.drop_index(op.f("ix_packages_building_id"), table_name="packages")
    op.drop_table("packages")
