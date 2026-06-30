"""initial_schema

Revision ID: 0001
Revises:
Create Date: 2026-06-11
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "datasets",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column(
            "source",
            sa.Enum("geo", "ncbi_gene", "pubmed", "uniprot", "upload", name="sourcetype"),
            nullable=False,
        ),
        sa.Column("external_id", sa.String(), nullable=False),
        sa.Column(
            "layer",
            sa.Enum("raw", "processed", "curated", "archive", name="datasetlayer"),
            nullable=False,
            server_default="raw",
        ),
        sa.Column("minio_bucket", sa.String(), nullable=False),
        sa.Column("minio_prefix", sa.String(), nullable=False),
        sa.Column("file_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_size", sa.BigInteger(), nullable=True),
        sa.Column("metadata_", JSONB, nullable=True),
        sa.Column("tags", ARRAY(sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.create_table(
        "provenance",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "dataset_id", UUID(as_uuid=True),
            sa.ForeignKey("datasets.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "source_dataset_id", UUID(as_uuid=True),
            sa.ForeignKey("datasets.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "action",
            sa.Enum("collection", "promotion", "pipeline", "manual", name="provenanceaction"),
            nullable=False,
        ),
        sa.Column(
            "layer_from",
            sa.Enum("raw", "processed", "curated", "archive", name="datasetlayer"),
            nullable=True,
        ),
        sa.Column(
            "layer_to",
            sa.Enum("raw", "processed", "curated", "archive", name="datasetlayer"),
            nullable=True,
        ),
        sa.Column("parameters", JSONB, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.create_table(
        "backup_jobs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "type",
            sa.Enum("daily", "weekly", "manual", name="backuptype"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum("pending", "running", "completed", "failed", name="backupstatus"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("target_path", sa.String(), nullable=False),
        sa.Column("total_size", sa.BigInteger(), nullable=True),
        sa.Column("file_count", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("backup_jobs")
    op.drop_table("datasets")
    op.drop_table("provenance")
    op.execute("DROP TYPE IF EXISTS backuptype")
    op.execute("DROP TYPE IF EXISTS backupstatus")
    op.execute("DROP TYPE IF EXISTS datasetlayer")
    op.execute("DROP TYPE IF EXISTS sourcetype")
