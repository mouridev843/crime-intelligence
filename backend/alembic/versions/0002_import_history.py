"""Historique des imports et lignes en anomalie

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "import_batch",
        sa.Column("id", sa.Integer, sa.Identity(), nullable=False),
        sa.Column("source", sa.String, nullable=False),
        sa.Column("filename", sa.String, nullable=False),
        sa.Column("file_hash", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        sa.Column("failure_reason", sa.String),
        sa.Column("rows_total", sa.Integer, server_default="0", nullable=False),
        sa.Column("rows_accepted", sa.Integer, server_default="0", nullable=False),
        sa.Column("rows_rejected", sa.Integer, server_default="0", nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name="pk_import_batch"),
        sa.CheckConstraint(
            "status IN ('completed', 'failed')", name=op.f("ck_import_batch_status_valid")
        ),
        sa.CheckConstraint(
            "rows_total = rows_accepted + rows_rejected",
            name=op.f("ck_import_batch_row_counts_match"),
        ),
    )
    op.create_index(
        "uq_import_batch_file_hash_completed",
        "import_batch",
        ["file_hash"],
        unique=True,
        postgresql_where=sa.text("status = 'completed'"),
    )

    op.create_table(
        "import_issue",
        sa.Column("id", sa.BigInteger, sa.Identity(), nullable=False),
        sa.Column("batch_id", sa.Integer, nullable=False),
        sa.Column("row_number", sa.Integer, nullable=False),
        sa.Column("severity", sa.String, nullable=False),
        sa.Column("field", sa.String),
        sa.Column("message", sa.String, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_import_issue"),
        sa.ForeignKeyConstraint(
            ["batch_id"],
            ["import_batch.id"],
            name="fk_import_issue_batch_id_import_batch",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "severity IN ('error', 'warning')", name=op.f("ck_import_issue_severity_valid")
        ),
    )
    op.create_index("ix_import_issue_batch_id", "import_issue", ["batch_id"])

    op.add_column("incident", sa.Column("import_batch_id", sa.Integer))
    op.create_foreign_key(
        "fk_incident_import_batch_id_import_batch",
        "incident",
        "import_batch",
        ["import_batch_id"],
        ["id"],
    )
    op.create_index("ix_incident_import_batch_id", "incident", ["import_batch_id"])


def downgrade() -> None:
    op.drop_column("incident", "import_batch_id")
    op.drop_table("import_issue")
    op.drop_table("import_batch")
