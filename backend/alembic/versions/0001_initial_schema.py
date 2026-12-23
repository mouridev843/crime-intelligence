"""Schéma initial : zones, population, catégories et incidents

Revision ID: 0001
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "region",
        sa.Column("id", sa.Integer, sa.Identity(), nullable=False),
        sa.Column("code", sa.String, nullable=False),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("geom", Geometry("MULTIPOLYGON", 4326, spatial_index=False), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_region"),
        sa.UniqueConstraint("code", name="uq_region_code"),
    )
    op.create_index("ix_region_geom", "region", ["geom"], postgresql_using="gist")

    op.create_table(
        "region_population",
        sa.Column("region_id", sa.Integer, nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("population", sa.Integer, nullable=False),
        sa.Column("source", sa.String, nullable=False),
        sa.PrimaryKeyConstraint("region_id", "year", name="pk_region_population"),
        sa.ForeignKeyConstraint(
            ["region_id"], ["region.id"], name="fk_region_population_region_id_region"
        ),
        sa.CheckConstraint("population > 0", name=op.f("ck_region_population_population_positive")),
    )

    op.create_table(
        "department",
        sa.Column("id", sa.Integer, sa.Identity(), nullable=False),
        sa.Column("region_id", sa.Integer, nullable=False),
        sa.Column("code", sa.String, nullable=False),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("geom", Geometry("MULTIPOLYGON", 4326, spatial_index=False), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_department"),
        sa.UniqueConstraint("code", name="uq_department_code"),
        sa.ForeignKeyConstraint(
            ["region_id"], ["region.id"], name="fk_department_region_id_region"
        ),
    )
    op.create_index("ix_department_region_id", "department", ["region_id"])
    op.create_index("ix_department_geom", "department", ["geom"], postgresql_using="gist")

    op.create_table(
        "incident_category",
        sa.Column("id", sa.Integer, sa.Identity(), nullable=False),
        sa.Column("code", sa.String, nullable=False),
        sa.Column("label", sa.String, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_incident_category"),
        sa.UniqueConstraint("code", name="uq_incident_category_code"),
    )

    op.create_table(
        "incident",
        sa.Column("id", sa.BigInteger, sa.Identity(), nullable=False),
        sa.Column("source", sa.String, nullable=False),
        sa.Column("external_ref", sa.String, nullable=False),
        sa.Column("category_id", sa.Integer, nullable=False),
        sa.Column("department_id", sa.Integer),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("location", Geometry("POINT", 4326, spatial_index=False)),
        sa.Column("location_precision", sa.String, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_incident"),
        sa.UniqueConstraint("source", "external_ref", name="uq_incident_source_external_ref"),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["incident_category.id"],
            name="fk_incident_category_id_incident_category",
        ),
        sa.ForeignKeyConstraint(
            ["department_id"], ["department.id"], name="fk_incident_department_id_department"
        ),
        sa.CheckConstraint(
            "location_precision IN ('exact', 'approximate', 'unknown')",
            name=op.f("ck_incident_location_precision_valid"),
        ),
        sa.CheckConstraint(
            "(location IS NULL) = (location_precision = 'unknown')",
            name=op.f("ck_incident_location_matches_precision"),
        ),
    )
    op.create_index("ix_incident_location", "incident", ["location"], postgresql_using="gist")
    op.create_index("ix_incident_occurred_at", "incident", ["occurred_at"])
    op.create_index(
        "ix_incident_category_id_occurred_at", "incident", ["category_id", "occurred_at"]
    )
    op.create_index(
        "ix_incident_department_id_occurred_at", "incident", ["department_id", "occurred_at"]
    )


def downgrade() -> None:
    # L'extension PostGIS est conservée : d'autres objets peuvent en dépendre.
    for table in ("incident", "incident_category", "department", "region_population", "region"):
        op.drop_table(table)
