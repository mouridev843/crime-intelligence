"""Tables de la base. Le schéma est expliqué dans docs/DATABASE.md."""

from datetime import datetime

from geoalchemy2 import Geometry, WKBElement
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    MetaData,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Noms de contraintes prévisibles : indispensables pour les modifier dans une migration.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Region(Base):
    __tablename__ = "region"
    __table_args__ = (Index("ix_region_geom", "geom", postgresql_using="gist"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    geom: Mapped[WKBElement] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False)
    )


class RegionPopulation(Base):
    __tablename__ = "region_population"
    __table_args__ = (CheckConstraint("population > 0", name="population_positive"),)

    region_id: Mapped[int] = mapped_column(ForeignKey("region.id"), primary_key=True)
    year: Mapped[int] = mapped_column(primary_key=True)
    population: Mapped[int]
    source: Mapped[str]


class Department(Base):
    __tablename__ = "department"
    __table_args__ = (Index("ix_department_geom", "geom", postgresql_using="gist"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("region.id"), index=True)
    code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    geom: Mapped[WKBElement] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False)
    )


class IncidentCategory(Base):
    __tablename__ = "incident_category"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    label: Mapped[str]


class Incident(Base):
    __tablename__ = "incident"
    __table_args__ = (
        UniqueConstraint("source", "external_ref"),
        CheckConstraint(
            "location_precision IN ('exact', 'approximate', 'unknown')",
            name="location_precision_valid",
        ),
        CheckConstraint(
            "(location IS NULL) = (location_precision = 'unknown')",
            name="location_matches_precision",
        ),
        Index("ix_incident_location", "location", postgresql_using="gist"),
        Index("ix_incident_occurred_at", "occurred_at"),
        Index("ix_incident_category_id_occurred_at", "category_id", "occurred_at"),
        Index("ix_incident_department_id_occurred_at", "department_id", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    source: Mapped[str]
    external_ref: Mapped[str]
    category_id: Mapped[int] = mapped_column(ForeignKey("incident_category.id"))
    department_id: Mapped[int | None] = mapped_column(ForeignKey("department.id"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    location: Mapped[WKBElement | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=False)
    )
    location_precision: Mapped[str]
