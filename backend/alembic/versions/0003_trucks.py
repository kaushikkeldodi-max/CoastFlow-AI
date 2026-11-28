"""Add inland truck tracking.

Revision ID: 0003_trucks
Revises: 0002_cargo_evidence
"""
from typing import Sequence, Union

from alembic import op
import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0003_trucks"
down_revision: Union[str, None] = "0002_cargo_evidence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    truck_status = postgresql.ENUM("en_route", "delivered", "idle", name="truck_status")
    truck_status.create(bind, checkfirst=True)
    # The enum is created explicitly above. Disable SQLAlchemy's automatic
    # create step when the enum is used as a table column, so retries after a
    # partially completed migration remain safe.
    truck_status.create_type = False

    op.create_table(
        "trucks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("cargo_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("origin_port", sa.String(length=255), nullable=False),
        sa.Column("destination_warehouse_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("current_lat", sa.Float(), nullable=False),
        sa.Column("current_lon", sa.Float(), nullable=False),
        sa.Column(
            "location",
            geoalchemy2.types.Geometry(
                geometry_type="POINT", srid=4326, spatial_index=False,
                from_text="ST_GeomFromEWKT", name="geometry",
            ),
            nullable=True,
        ),
        sa.Column("speed", sa.Float(), nullable=True),
        sa.Column("status", truck_status, nullable=False, server_default="en_route"),
        sa.Column("eta", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_updated", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("speed IS NULL OR speed >= 0", name="ck_trucks_speed_non_negative"),
        sa.ForeignKeyConstraint(["cargo_id"], ["cargo.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["destination_warehouse_id"], ["warehouses.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_trucks_name", "trucks", ["name"], unique=True)
    op.create_index("ix_trucks_cargo_id", "trucks", ["cargo_id"], unique=False)
    op.create_index("ix_trucks_destination_warehouse_id", "trucks", ["destination_warehouse_id"], unique=False)
    op.create_index("ix_trucks_status", "trucks", ["status"], unique=False)
    op.create_index("ix_trucks_last_updated", "trucks", ["last_updated"], unique=False)
    op.create_index("idx_trucks_location", "trucks", ["location"], unique=False, postgresql_using="gist")


def downgrade() -> None:
    op.drop_index("idx_trucks_location", table_name="trucks")
    op.drop_index("ix_trucks_last_updated", table_name="trucks")
    op.drop_index("ix_trucks_status", table_name="trucks")
    op.drop_index("ix_trucks_destination_warehouse_id", table_name="trucks")
    op.drop_index("ix_trucks_cargo_id", table_name="trucks")
    op.drop_index("ix_trucks_name", table_name="trucks")
    op.drop_table("trucks")
    postgresql.ENUM(name="truck_status").drop(op.get_bind(), checkfirst=True)
