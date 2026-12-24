"""Point d'entrée : uvicorn crime_intel.api.main:app"""

from collections.abc import Iterator
from datetime import date, timedelta
from functools import cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import Connection, Engine, create_engine

from crime_intel.ml.clustering import Method
from crime_intel.services import clusters, mapping, statistics, temporal
from crime_intel.services.statistics import Filters, Period
from crime_intel.settings import settings

MAX_PERIOD = timedelta(days=366 * 10)

app = FastAPI(
    title="Crime Intelligence",
    description="Statistiques agrégées. Les effectifs de 1 à 4 sont masqués (null).",
)


@cache
def get_engine() -> Engine:
    return create_engine(settings.database_url, pool_pre_ping=True)


def get_connection() -> Iterator[Connection]:
    with get_engine().connect() as connection:
        yield connection.execution_options(postgresql_readonly=True)


Database = Annotated[Connection, Depends(get_connection)]


def get_filters(
    connection: Database,
    start: Annotated[date, Query(description="Premier jour inclus")],
    end: Annotated[date, Query(description="Dernier jour inclus")],
    category: str | None = None,
    department: str | None = None,
) -> Filters:
    if start > end:
        raise HTTPException(422, "la date de début doit précéder la date de fin")
    if start.year < 1900 or end.year > 2100 or end - start > MAX_PERIOD:
        raise HTTPException(422, "période trop longue ou hors limites")
    filters = Filters(Period(start, end), category, department)
    try:
        statistics.check_filters(connection, filters)
    except statistics.UnknownFilterError as error:
        raise HTTPException(422, str(error)) from error
    return filters


SelectedFilters = Annotated[Filters, Depends(get_filters)]


@app.get("/api/metadata")
def read_metadata(connection: Database) -> statistics.Metadata:
    """Bornes des données et valeurs possibles des filtres."""
    return statistics.get_metadata(connection)


@app.get("/api/statistics/summary")
def read_summary(connection: Database, filters: SelectedFilters) -> statistics.Summary:
    """Totaux, et évolution par rapport à la même période un an plus tôt."""
    return statistics.get_summary(connection, filters)


@app.get("/api/statistics/categories")
def read_categories(
    connection: Database, filters: SelectedFilters
) -> list[statistics.CategoryCount]:
    """Répartition par catégorie. Le filtre de catégorie est ignoré."""
    return statistics.get_categories(connection, filters)


@app.get("/api/statistics/monthly")
def read_monthly(connection: Database, filters: SelectedFilters) -> list[statistics.MonthCount]:
    """Moyenne quotidienne de chaque mois, et celle du même mois un an plus tôt."""
    return statistics.get_monthly(connection, filters)


@app.get("/api/statistics/areas")
def read_areas(connection: Database, filters: SelectedFilters) -> statistics.Areas:
    """Répartition par région et département. Le filtre de département est ignoré."""
    return statistics.get_areas(connection, filters)


@app.get("/api/statistics/temporal")
def read_temporal(connection: Database, filters: SelectedFilters) -> temporal.TemporalAnalysis:
    """Profils par heure, jour et mois. Chaque écart à la moyenne a sa marge d'erreur."""
    return temporal.get_temporal_analysis(connection, filters)


@app.get("/api/map/departments")
def read_department_contours(connection: Database) -> list[mapping.DepartmentContour]:
    """Contours simplifiés, au format GeoJSON."""
    return mapping.get_department_contours(connection)


@app.get("/api/map/hexagons")
def read_hexagons(
    connection: Database,
    filters: SelectedFilters,
    side_m: Annotated[
        mapping.HexagonSide, Query(description="Côté d'une maille, en mètres")
    ] = mapping.HexagonSide.MEDIUM,
) -> mapping.HexagonGrid:
    """Incidents agrégés par maille. Les mailles de 1 à 4 incidents sont seulement comptées."""
    return mapping.get_hexagon_grid(connection, filters, side_m)


@app.get("/api/map/clusters")
def read_clusters(
    connection: Database,
    filters: SelectedFilters,
    method: Annotated[Method, Query(description="Algorithme de regroupement")] = Method.DBSCAN,
) -> clusters.ClusterAnalysis:
    """Regroupements détectés, résumés par des ellipses. Aucune position n'est renvoyée."""
    return clusters.get_clusters(connection, filters, method)
