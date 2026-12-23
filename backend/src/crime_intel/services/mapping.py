"""Données de la carte : contours simplifiés et grille d'hexagones agrégée.

Aucune position individuelle ne sort de ce module.
"""

import json
from dataclasses import dataclass
from enum import IntEnum
from typing import Any

from geoalchemy2 import Geometry
from sqlalchemy import Connection, column, func, select

from crime_intel.db.models import Department, Incident
from crime_intel.services.statistics import MIN_DISPLAYED_COUNT, Filters, filter_conditions

METRIC_SRID = 32628
CONTOUR_TOLERANCE_DEGREES = 0.001  # environ 100 m
COORDINATE_DECIMALS = 5  # environ 1 m


class HexagonSide(IntEnum):
    """Côtés autorisés, en mètres. Une maille plus fine montrerait presque des positions."""

    SMALL = 250
    MEDIUM = 500
    LARGE = 1000


@dataclass(frozen=True)
class DepartmentContour:
    code: str
    name: str
    geometry: dict[str, Any]


@dataclass(frozen=True)
class Hexagon:
    incidents: int
    geometry: dict[str, Any]


@dataclass(frozen=True)
class HexagonGrid:
    """`masked_cells` compte les mailles de 1 à 4 incidents, qui ne sont pas renvoyées."""

    side_m: int
    hexagons: list[Hexagon]
    masked_cells: int


def get_department_contours(connection: Connection) -> list[DepartmentContour]:
    """Contours des départements des régions couvertes par les données."""
    covered_regions = (
        select(Department.region_id)
        .join(Incident, Incident.department_id == Department.id)
        .distinct()
    )
    # ST_CoverageSimplify simplifie les départements ensemble : leurs frontières
    # communes restent jointives, sans trou ni chevauchement.
    simplified = (
        select(
            Department.code,
            Department.name,
            func.ST_CoverageSimplify(Department.geom, CONTOUR_TOLERANCE_DEGREES, type_=Geometry)
            .over()
            .label("geom"),
        )
        .where(Department.region_id.in_(covered_regions))
        .subquery()
    )
    rows = connection.execute(
        select(
            simplified.c.code,
            simplified.c.name,
            func.ST_AsGeoJSON(simplified.c.geom, COORDINATE_DECIMALS),
        ).order_by(simplified.c.name)
    )
    return [DepartmentContour(code, name, json.loads(geometry)) for code, name, geometry in rows]


def get_hexagon_grid(connection: Connection, filters: Filters, side: HexagonSide) -> HexagonGrid:
    points = (
        select(func.ST_Transform(Incident.location, METRIC_SRID, type_=Geometry).label("geom"))
        .where(Incident.location.is_not(None), *filter_conditions(filters))
        .subquery()
    )
    hexagon = (
        func.ST_HexagonGrid(side.value, points.c.geom)
        .table_valued(column("geom", Geometry), "i", "j")
        .lateral("hexagon")
    )
    cells = (
        select(hexagon.c.geom.label("geom"), func.count().label("incidents"))
        .select_from(points.join(hexagon, func.ST_Intersects(hexagon.c.geom, points.c.geom)))
        .group_by(hexagon.c.geom)
        .subquery()
    )
    masked = connection.scalar(select(func.count()).where(cells.c.incidents < MIN_DISPLAYED_COUNT))
    rows = connection.execute(
        select(
            cells.c.incidents,
            func.ST_AsGeoJSON(func.ST_Transform(cells.c.geom, 4326), COORDINATE_DECIMALS),
        ).where(cells.c.incidents >= MIN_DISPLAYED_COUNT)
    )
    return HexagonGrid(
        side_m=side.value,
        hexagons=[Hexagon(incidents, json.loads(geometry)) for incidents, geometry in rows],
        masked_cells=masked or 0,
    )
