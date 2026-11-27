"""Initial PostGIS schema for CoastFlow AI coastal logistics platform.

Revision ID: 0001_initial_postgis_schema
Revises:
Create Date: 2026-11-27 12:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001_initial_postgis_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Ensure PostGIS extension is enabled
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis;")

    # 1. ports
    op.create_table(
        "ports",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column(
            "location",
            geoalchemy2.types.Geometry(
                geometry_type="POINT",
                srid=4326,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
            ),
            nullable=True,
        ),
        sa.Column("total_berths", sa.Integer(), nullable=False),
        sa.Column("available_berths", sa.Integer(), nullable=False),
        sa.CheckConstraint("total_berths >= 0", name="ck_ports_total_berths_non_negative"),
        sa.CheckConstraint("available_berths >= 0", name="ck_ports_available_berths_non_negative"),
        sa.CheckConstraint("available_berths <= total_berths", name="ck_ports_available_lte_total"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_ports_name", "ports", ["name"], unique=True)
    op.create_index(
        "idx_ports_location", "ports", ["location"], unique=False, postgresql_using="gist"
    )

    # 2. vessels
    op.create_table(
        "vessels",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("mmsi", sa.String(length=20), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column(
            "location",
            geoalchemy2.types.Geometry(
                geometry_type="POINT",
                srid=4326,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
            ),
            nullable=True,
        ),
        sa.Column("speed", sa.Float(), nullable=True),
        sa.Column("heading", sa.Float(), nullable=True),
        sa.Column("destination_port", sa.String(length=255), nullable=True),
        sa.Column("eta", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "last_updated",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("speed IS NULL OR speed >= 0", name="ck_vessels_speed_non_negative"),
        sa.CheckConstraint(
            "heading IS NULL OR (heading >= 0 AND heading <= 360)",
            name="ck_vessels_heading_range",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("mmsi"),
    )
    op.create_index("ix_vessels_mmsi", "vessels", ["mmsi"], unique=True)
    op.create_index("ix_vessels_destination_port", "vessels", ["destination_port"], unique=False)
    op.create_index("ix_vessels_last_updated", "vessels", ["last_updated"], unique=False)
    op.create_index(
        "idx_vessels_location", "vessels", ["location"], unique=False, postgresql_using="gist"
    )

    # 3. warehouses
    op.create_table(
        "warehouses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column(
            "location",
            geoalchemy2.types.Geometry(
                geometry_type="POINT",
                srid=4326,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
            ),
            nullable=True,
        ),
        sa.Column("capacity", sa.Float(), nullable=False),
        sa.Column("current_utilization", sa.Float(), nullable=False),
        sa.CheckConstraint("capacity > 0", name="ck_warehouses_capacity_positive"),
        sa.CheckConstraint(
            "current_utilization >= 0", name="ck_warehouses_utilization_non_negative"
        ),
        sa.CheckConstraint(
            "current_utilization <= capacity", name="ck_warehouses_utilization_lte_capacity"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_warehouses_name", "warehouses", ["name"], unique=True)
    op.create_index(
        "idx_warehouses_location",
        "warehouses",
        ["location"],
        unique=False,
        postgresql_using="gist",
    )

    # 4. cargo
    op.create_table(
        "cargo",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("vessel_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("type", sa.String(length=100), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("destination_warehouse_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.CheckConstraint("weight > 0", name="ck_cargo_weight_positive"),
        sa.ForeignKeyConstraint(
            ["destination_warehouse_id"], ["warehouses.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["vessel_id"], ["vessels.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cargo_vessel_id", "cargo", ["vessel_id"], unique=False)
    op.create_index(
        "ix_cargo_destination_warehouse_id",
        "cargo",
        ["destination_warehouse_id"],
        unique=False,
    )
    op.create_index("ix_cargo_status", "cargo", ["status"], unique=False)

    # 5. weather_events
    op.create_table(
        "weather_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("type", sa.String(length=100), nullable=False),
        sa.Column("severity", sa.String(length=50), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column(
            "location",
            geoalchemy2.types.Geometry(
                geometry_type="POINT",
                srid=4326,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
            ),
            nullable=True,
        ),
        sa.Column("radius_km", sa.Float(), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("radius_km > 0", name="ck_weather_events_radius_positive"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_weather_events_type", "weather_events", ["type"], unique=False)
    op.create_index("ix_weather_events_severity", "weather_events", ["severity"], unique=False)
    op.create_index(
        "ix_weather_events_start_time", "weather_events", ["start_time"], unique=False
    )
    op.create_index(
        "idx_weather_events_location",
        "weather_events",
        ["location"],
        unique=False,
        postgresql_using="gist",
    )

    # 6. contacts
    op.create_table(
        "contacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=100), nullable=False),
        sa.Column("organization", sa.String(length=255), nullable=False),
        sa.Column("phone", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("port_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.ForeignKeyConstraint(["port_id"], ["ports.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_contacts_email", "contacts", ["email"], unique=True)
    op.create_index("ix_contacts_port_id", "contacts", ["port_id"], unique=False)

    # 7. alerts
    op.create_table(
        "alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("type", sa.String(length=100), nullable=False),
        sa.Column("severity", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("related_vessel_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("related_port_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "resolved",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["related_port_id"], ["ports.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["related_vessel_id"], ["vessels.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_alerts_type", "alerts", ["type"], unique=False)
    op.create_index("ix_alerts_severity", "alerts", ["severity"], unique=False)
    op.create_index("ix_alerts_related_vessel_id", "alerts", ["related_vessel_id"], unique=False)
    op.create_index("ix_alerts_related_port_id", "alerts", ["related_port_id"], unique=False)
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"], unique=False)
    op.create_index("ix_alerts_resolved", "alerts", ["resolved"], unique=False)

    # 8. messages
    op.create_table(
        "messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("alert_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("contact_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("message_text", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_messages_alert_id", "messages", ["alert_id"], unique=False)
    op.create_index("ix_messages_contact_id", "messages", ["contact_id"], unique=False)
    op.create_index("ix_messages_created_at", "messages", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_messages_created_at", table_name="messages")
    op.drop_index("ix_messages_contact_id", table_name="messages")
    op.drop_index("ix_messages_alert_id", table_name="messages")
    op.drop_table("messages")

    op.drop_index("ix_alerts_resolved", table_name="alerts")
    op.drop_index("ix_alerts_created_at", table_name="alerts")
    op.drop_index("ix_alerts_related_port_id", table_name="alerts")
    op.drop_index("ix_alerts_related_vessel_id", table_name="alerts")
    op.drop_index("ix_alerts_severity", table_name="alerts")
    op.drop_index("ix_alerts_type", table_name="alerts")
    op.drop_table("alerts")

    op.drop_index("ix_contacts_port_id", table_name="contacts")
    op.drop_index("ix_contacts_email", table_name="contacts")
    op.drop_table("contacts")

    op.drop_index("idx_weather_events_location", table_name="weather_events")
    op.drop_index("ix_weather_events_start_time", table_name="weather_events")
    op.drop_index("ix_weather_events_severity", table_name="weather_events")
    op.drop_index("ix_weather_events_type", table_name="weather_events")
    op.drop_table("weather_events")

    op.drop_index("ix_cargo_status", table_name="cargo")
    op.drop_index("ix_cargo_destination_warehouse_id", table_name="cargo")
    op.drop_index("ix_cargo_vessel_id", table_name="cargo")
    op.drop_table("cargo")

    op.drop_index("idx_warehouses_location", table_name="warehouses")
    op.drop_index("ix_warehouses_name", table_name="warehouses")
    op.drop_table("warehouses")

    op.drop_index("idx_vessels_location", table_name="vessels")
    op.drop_index("ix_vessels_last_updated", table_name="vessels")
    op.drop_index("ix_vessels_destination_port", table_name="vessels")
    op.drop_index("ix_vessels_mmsi", table_name="vessels")
    op.drop_table("vessels")

    op.drop_index("idx_ports_location", table_name="ports")
    op.drop_index("ix_ports_name", table_name="ports")
    op.drop_table("ports")

