import uuid
from datetime import datetime
from typing import List, Optional

from geoalchemy2 import Geometry
from geoalchemy2.elements import WKTElement
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Enum,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def make_point(lon: float, lat: float) -> WKTElement:
    """Build a PostGIS SRID 4326 POINT WKTElement from (lon, lat)."""
    return WKTElement(f"POINT({lon} {lat})", srid=4326)


class Port(Base):
    __tablename__ = "ports"
    __table_args__ = (
        CheckConstraint("total_berths >= 0", name="ck_ports_total_berths_non_negative"),
        CheckConstraint("available_berths >= 0", name="ck_ports_available_berths_non_negative"),
        CheckConstraint("available_berths <= total_berths", name="ck_ports_available_lte_total"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    location: Mapped[Optional[WKTElement]] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=True),
        nullable=True,
    )
    total_berths: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    available_berths: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relationships
    contacts: Mapped[List["Contact"]] = relationship(
        "Contact", back_populates="port", cascade="all, delete-orphan"
    )
    alerts: Mapped[List["Alert"]] = relationship(
        "Alert", back_populates="related_port"
    )

    def __repr__(self) -> str:
        return f"<Port(id={self.id}, name='{self.name}', berths={self.available_berths}/{self.total_berths})>"


class Vessel(Base):
    __tablename__ = "vessels"
    __table_args__ = (
        CheckConstraint("speed IS NULL OR speed >= 0", name="ck_vessels_speed_non_negative"),
        CheckConstraint(
            "heading IS NULL OR (heading >= 0 AND heading <= 360)",
            name="ck_vessels_heading_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    mmsi: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    location: Mapped[Optional[WKTElement]] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=True),
        nullable=True,
    )
    speed: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    heading: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    destination_port: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    eta: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        index=True,
    )

    # Relationships
    cargo_items: Mapped[List["Cargo"]] = relationship(
        "Cargo", back_populates="vessel", cascade="all, delete-orphan"
    )
    alerts: Mapped[List["Alert"]] = relationship(
        "Alert", back_populates="related_vessel"
    )

    def __repr__(self) -> str:
        return f"<Vessel(id={self.id}, name='{self.name}', mmsi='{self.mmsi}')>"


class Warehouse(Base):
    __tablename__ = "warehouses"
    __table_args__ = (
        CheckConstraint("capacity > 0", name="ck_warehouses_capacity_positive"),
        CheckConstraint("current_utilization >= 0", name="ck_warehouses_utilization_non_negative"),
        CheckConstraint("current_utilization <= capacity", name="ck_warehouses_utilization_lte_capacity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    location: Mapped[Optional[WKTElement]] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=True),
        nullable=True,
    )
    capacity: Mapped[float] = mapped_column(Float, nullable=False)
    current_utilization: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Relationships
    cargo_items: Mapped[List["Cargo"]] = relationship(
        "Cargo", back_populates="destination_warehouse"
    )
    trucks: Mapped[List["Truck"]] = relationship(
        "Truck", back_populates="destination_warehouse"
    )

    def __repr__(self) -> str:
        return f"<Warehouse(id={self.id}, name='{self.name}', util={self.current_utilization}/{self.capacity})>"


class Cargo(Base):
    __tablename__ = "cargo"
    __table_args__ = (
        CheckConstraint("weight > 0", name="ck_cargo_weight_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    vessel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("vessels.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit: Mapped[str] = mapped_column(String(50), nullable=False, default="units")
    container_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    seal_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    high_value: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    destination_warehouse_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("warehouses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="in_transit", index=True
    )

    # Relationships
    vessel: Mapped["Vessel"] = relationship("Vessel", back_populates="cargo_items")
    destination_warehouse: Mapped[Optional["Warehouse"]] = relationship(
        "Warehouse", back_populates="cargo_items"
    )
    evidence_images: Mapped[List["CargoEvidenceImage"]] = relationship(
        "CargoEvidenceImage", back_populates="cargo", cascade="all, delete-orphan"
    )
    trucks: Mapped[List["Truck"]] = relationship("Truck", back_populates="cargo")

    def __repr__(self) -> str:
        return f"<Cargo(id={self.id}, type='{self.type}', weight={self.weight}, status='{self.status}')>"


class Truck(Base):
    __tablename__ = "trucks"
    __table_args__ = (
        CheckConstraint("speed IS NULL OR speed >= 0", name="ck_trucks_speed_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    cargo_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cargo.id", ondelete="SET NULL"), nullable=True, index=True
    )
    origin_port: Mapped[str] = mapped_column(String(255), nullable=False)
    destination_warehouse_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("warehouses.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    current_lat: Mapped[float] = mapped_column(Float, nullable=False)
    current_lon: Mapped[float] = mapped_column(Float, nullable=False)
    location: Mapped[Optional[WKTElement]] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=True), nullable=True
    )
    speed: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("en_route", "delivered", "idle", name="truck_status"),
        nullable=False,
        default="en_route",
        index=True,
    )
    eta: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now(), index=True
    )

    cargo: Mapped[Optional["Cargo"]] = relationship("Cargo", back_populates="trucks")
    destination_warehouse: Mapped["Warehouse"] = relationship("Warehouse", back_populates="trucks")

    def __repr__(self) -> str:
        return f"<Truck(id={self.id}, name='{self.name}', status='{self.status}')>"


class CargoEvidenceImage(Base):
    __tablename__ = "cargo_evidence_images"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cargo_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cargo.id", ondelete="CASCADE"), nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    cargo: Mapped["Cargo"] = relationship("Cargo", back_populates="evidence_images")


class WeatherEvent(Base):
    __tablename__ = "weather_events"
    __table_args__ = (
        CheckConstraint("radius_km > 0", name="ck_weather_events_radius_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    location: Mapped[Optional[WKTElement]] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=True),
        nullable=True,
    )
    radius_km: Mapped[float] = mapped_column(Float, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<WeatherEvent(id={self.id}, type='{self.type}', severity='{self.severity}', radius_km={self.radius_km})>"


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(100), nullable=False)
    organization: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    port_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ports.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Relationships
    port: Mapped[Optional["Port"]] = relationship("Port", back_populates="contacts")
    messages: Mapped[List["Message"]] = relationship(
        "Message", back_populates="contact", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Contact(id={self.id}, name='{self.name}', role='{self.role}')>"


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    related_vessel_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("vessels.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    related_port_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ports.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )
    resolved: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false", index=True
    )

    # Relationships
    related_vessel: Mapped[Optional["Vessel"]] = relationship("Vessel", back_populates="alerts")
    related_port: Mapped[Optional["Port"]] = relationship("Port", back_populates="alerts")
    messages: Mapped[List["Message"]] = relationship(
        "Message", back_populates="alert", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Alert(id={self.id}, type='{self.type}', severity='{self.severity}', resolved={self.resolved})>"


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    alert_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("alerts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    contact_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("contacts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    # Relationships
    alert: Mapped["Alert"] = relationship("Alert", back_populates="messages")
    contact: Mapped["Contact"] = relationship("Contact", back_populates="messages")

    def __repr__(self) -> str:
        return f"<Message(id={self.id}, alert_id={self.alert_id}, contact_id={self.contact_id})>"

