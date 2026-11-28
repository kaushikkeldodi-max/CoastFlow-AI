"""Add cargo inventory metadata and pre-loading evidence images."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0002_cargo_evidence"
down_revision = "0001_initial_postgis_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cargo", sa.Column("description", sa.String(length=500), nullable=True))
    op.add_column("cargo", sa.Column("quantity", sa.Integer(), server_default="1", nullable=False))
    op.add_column("cargo", sa.Column("unit", sa.String(length=50), server_default="units", nullable=False))
    op.add_column("cargo", sa.Column("container_id", sa.String(length=100), nullable=True))
    op.add_column("cargo", sa.Column("seal_number", sa.String(length=100), nullable=True))
    op.add_column("cargo", sa.Column("high_value", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.create_index("ix_cargo_container_id", "cargo", ["container_id"], unique=False)
    op.create_index("ix_cargo_seal_number", "cargo", ["seal_number"], unique=False)
    op.create_check_constraint("ck_cargo_quantity_positive", "cargo", "quantity > 0")

    op.create_table(
        "cargo_evidence_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("cargo_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cargo_id"], ["cargo.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cargo_evidence_images_cargo_id", "cargo_evidence_images", ["cargo_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_cargo_evidence_images_cargo_id", table_name="cargo_evidence_images")
    op.drop_table("cargo_evidence_images")
    op.drop_constraint("ck_cargo_quantity_positive", "cargo", type_="check")
    op.drop_index("ix_cargo_seal_number", table_name="cargo")
    op.drop_index("ix_cargo_container_id", table_name="cargo")
    op.drop_column("cargo", "high_value")
    op.drop_column("cargo", "seal_number")
    op.drop_column("cargo", "container_id")
    op.drop_column("cargo", "unit")
    op.drop_column("cargo", "quantity")
    op.drop_column("cargo", "description")
