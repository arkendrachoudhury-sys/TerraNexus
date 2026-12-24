"""Create remote-sensing metadata and provenance tables.

Revision ID: 0001_remote_sensing
Revises:
Create Date: 2026-12-25
"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op

revision: str = "0001_remote_sensing"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _uuid_column(name: str = "id", *, primary_key: bool = False) -> sa.Column:
    return sa.Column(
        name,
        sa.Uuid(as_uuid=True),
        primary_key=primary_key,
        nullable=not primary_key,
        server_default=sa.text("gen_random_uuid()") if primary_key else None,
    )


def _json_column(name: str, *, is_list: bool = False) -> sa.Column:
    default = "'[]'::json" if is_list else "'{}'::json"
    return sa.Column(
        name,
        sa.JSON(),
        nullable=False,
        server_default=sa.text(default),
    )


def upgrade() -> None:
    op.create_table(
        "rs_datasets",
        _uuid_column(primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("source", sa.String(512), nullable=False),
        sa.Column("license", sa.String(255)),
        sa.Column("acquired_at", sa.DateTime(timezone=True)),
        sa.Column("crs", sa.String(128)),
        sa.Column("resolution_x", sa.Float()),
        sa.Column("resolution_y", sa.Float()),
        sa.Column("nodata", sa.Float()),
        sa.Column(
            "footprint",
            geoalchemy2.Geometry(geometry_type="GEOMETRY", srid=4326, spatial_index=False),
        ),
        _json_column("metadata_json"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index(
        "idx_rs_datasets_footprint",
        "rs_datasets",
        ["footprint"],
        postgresql_using="gist",
    )

    op.create_table(
        "rs_algorithms",
        _uuid_column(primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("version", sa.String(80), nullable=False),
        sa.Column("method", sa.Text(), nullable=False),
        sa.Column("description", sa.Text()),
        _json_column("input_schema"),
        _json_column("output_formats", is_list=True),
        _json_column("limitations", is_list=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("name", "version", name="uq_rs_algorithms_name_version"),
    )

    op.create_table(
        "rs_stac_items",
        _uuid_column(primary_key=True),
        sa.Column(
            "dataset_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_datasets.id", ondelete="RESTRICT"),
        ),
        sa.Column("catalog_url", sa.String(1024), nullable=False),
        sa.Column("collection_id", sa.String(255), nullable=False),
        sa.Column("stac_item_id", sa.String(512), nullable=False),
        sa.Column("license", sa.String(255)),
        sa.Column("acquired_at", sa.DateTime(timezone=True)),
        _json_column("item_metadata"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint(
            "catalog_url",
            "collection_id",
            "stac_item_id",
            name="uq_rs_stac_items_catalog_collection_item",
        ),
    )
    op.create_index("ix_rs_stac_items_dataset_id", "rs_stac_items", ["dataset_id"])

    op.create_table(
        "rs_processing_jobs",
        _uuid_column(primary_key=True),
        sa.Column(
            "algorithm_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_algorithms.id", ondelete="RESTRICT"),
        ),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("error_summary", sa.Text()),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')",
            name="ck_rs_processing_jobs_status",
        ),
    )

    op.create_table(
        "rs_processing_parameters",
        _uuid_column(primary_key=True),
        sa.Column(
            "job_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_processing_jobs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("value", sa.JSON(), nullable=False),
        sa.UniqueConstraint("job_id", "name", name="uq_rs_processing_parameters_job_name"),
    )
    op.create_index("ix_rs_processing_parameters_job_id", "rs_processing_parameters", ["job_id"])

    op.create_table(
        "rs_output_assets",
        _uuid_column(primary_key=True),
        sa.Column(
            "job_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_processing_jobs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "dataset_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_datasets.id", ondelete="RESTRICT"),
        ),
        sa.Column("uri", sa.String(2048), nullable=False),
        sa.Column("media_type", sa.String(255)),
        sa.Column("size_bytes", sa.Integer()),
        sa.Column("sha256", sa.String(64)),
        sa.Column("crs", sa.String(128)),
        sa.Column("resolution_x", sa.Float()),
        sa.Column("resolution_y", sa.Float()),
        sa.Column("nodata", sa.Float()),
        _json_column("metadata_json"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_rs_output_assets_job_id", "rs_output_assets", ["job_id"])

    op.create_table(
        "rs_provenance_records",
        _uuid_column(primary_key=True),
        sa.Column(
            "dataset_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_datasets.id", ondelete="RESTRICT"),
        ),
        sa.Column(
            "job_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_processing_jobs.id", ondelete="RESTRICT"),
        ),
        sa.Column("source", sa.String(1024)),
        sa.Column("license", sa.String(255)),
        sa.Column("acquired_at", sa.DateTime(timezone=True)),
        _json_column("processing_parameters"),
        _json_column("software_versions"),
        _json_column("lineage", is_list=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint(
            "dataset_id IS NOT NULL OR job_id IS NOT NULL",
            name="ck_rs_provenance_dataset_or_job",
        ),
    )
    op.create_index("ix_rs_provenance_records_dataset_id", "rs_provenance_records", ["dataset_id"])
    op.create_index("ix_rs_provenance_records_job_id", "rs_provenance_records", ["job_id"])

    op.create_table(
        "rs_validation_reports",
        _uuid_column(primary_key=True),
        sa.Column(
            "job_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_processing_jobs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "dataset_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("rs_datasets.id", ondelete="RESTRICT"),
        ),
        sa.Column("method", sa.String(255), nullable=False),
        sa.Column("reference_source", sa.String(1024)),
        sa.Column("sample_count", sa.Integer()),
        _json_column("metrics"),
        _json_column("uncertainty"),
        _json_column("limitations", is_list=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_rs_validation_reports_job_id", "rs_validation_reports", ["job_id"])


def downgrade() -> None:
    op.drop_index("ix_rs_validation_reports_job_id", table_name="rs_validation_reports")
    op.drop_table("rs_validation_reports")
    op.drop_index("ix_rs_provenance_records_job_id", table_name="rs_provenance_records")
    op.drop_index("ix_rs_provenance_records_dataset_id", table_name="rs_provenance_records")
    op.drop_table("rs_provenance_records")
    op.drop_index("ix_rs_output_assets_job_id", table_name="rs_output_assets")
    op.drop_table("rs_output_assets")
    op.drop_index("ix_rs_processing_parameters_job_id", table_name="rs_processing_parameters")
    op.drop_table("rs_processing_parameters")
    op.drop_table("rs_processing_jobs")
    op.drop_index("ix_rs_stac_items_dataset_id", table_name="rs_stac_items")
    op.drop_table("rs_stac_items")
    op.drop_table("rs_algorithms")
    op.drop_index("idx_rs_datasets_footprint", table_name="rs_datasets")
    op.drop_table("rs_datasets")
