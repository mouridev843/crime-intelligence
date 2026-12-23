"""Regroupements spatiaux affichés sur la carte.

Les positions sont lues ici et transmises à `ml` ; seules des ellipses en ressortent.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
import shapely
from geoalchemy2 import Geography, Geometry
from pyproj import Transformer
from sqlalchemy import Connection, cast, func, select

from crime_intel.db.models import Department, Incident
from crime_intel.ml.clustering import (
    Ellipse,
    Method,
    Parameter,
    density_ratio,
    find_clusters,
    fit_ellipse,
)
from crime_intel.services.mapping import COORDINATE_DECIMALS, METRIC_SRID
from crime_intel.services.statistics import Filters, filter_conditions, mask

_TO_DEGREES = Transformer.from_crs(f"EPSG:{METRIC_SRID}", "EPSG:4326", always_xy=True)


@dataclass(frozen=True)
class Cluster:
    """`density_ratio` : densité dans l'ellipse, rapportée à la moyenne de la zone étudiée."""

    rank: int
    incidents: int
    area_km2: float
    density_ratio: float
    geometry: dict[str, Any]


@dataclass(frozen=True)
class ClusterAnalysis:
    """`excluded` compte les incidents sans position exacte, que l'analyse ignore."""

    method: Method
    parameters: list[Parameter]
    analyzed: int | None
    excluded: int | None
    clusters: list[Cluster]


def get_clusters(connection: Connection, filters: Filters, method: Method) -> ClusterAnalysis:
    conditions = filter_conditions(filters)
    # Une position approximative est souvent un point par défaut, partagé par de nombreux
    # incidents : elle créerait un faux regroupement.
    is_exact = Incident.location_precision == "exact"
    metric = func.ST_Transform(Incident.location, METRIC_SRID, type_=Geometry)
    rows = connection.execute(
        select(func.ST_X(metric), func.ST_Y(metric))
        .where(is_exact, *conditions)
        .order_by(Incident.id)
    ).all()
    excluded = connection.scalar(select(func.count(Incident.id)).where(~is_exact, *conditions))
    points = np.array([tuple(row) for row in rows], dtype=np.float64).reshape(-1, 2)

    area_m2 = _studied_area_m2(connection, filters)
    if area_m2 is None:
        return ClusterAnalysis(method, [], mask(len(points)), mask(excluded or 0), [])
    result = find_clusters(points, area_m2, method)
    clusters = []
    for label in range(result.labels.max(initial=-1) + 1):
        members = points[result.labels == label]
        ellipse = fit_ellipse(members)
        clusters.append(
            Cluster(
                rank=label + 1,
                incidents=len(members),
                area_km2=round(ellipse.area_m2 / 1e6, 2),
                density_ratio=round(density_ratio(members, ellipse, len(points) / area_m2), 1),
                geometry=_to_geojson(ellipse),
            )
        )
    return ClusterAnalysis(
        method, result.parameters, mask(len(points)), mask(excluded or 0), clusters
    )


def _studied_area_m2(connection: Connection, filters: Filters) -> float | None:
    """Surface du département choisi, sinon des régions couvertes par les données."""
    statement = select(func.sum(func.ST_Area(cast(Department.geom, Geography))))
    if filters.department is not None:
        statement = statement.where(Department.code == filters.department)
    else:
        covered_regions = select(Department.region_id).join(
            Incident, Incident.department_id == Department.id
        )
        statement = statement.where(Department.region_id.in_(covered_regions))
    area: float | None = connection.scalar(statement)
    return area


def _to_geojson(ellipse: Ellipse) -> dict[str, Any]:
    contour = ellipse.contour()
    longitude, latitude = _TO_DEGREES.transform(contour[:, 0], contour[:, 1])
    polygon = shapely.Polygon(
        np.column_stack((longitude, latitude)).round(COORDINATE_DECIMALS).tolist()
    )
    geometry: dict[str, Any] = shapely.geometry.mapping(polygon)
    return geometry
