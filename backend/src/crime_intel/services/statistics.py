"""Statistiques agrégées du tableau de bord.

Un effectif de 1 à 4 est masqué (None), ainsi que tout ce qui permettrait de le recalculer
dans la même ligne. Zéro reste affiché.
"""

from collections.abc import Hashable
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import ColumnElement, Connection, cast, func, select
from sqlalchemy.dialects.postgresql import distinct_on

from crime_intel.db.models import (
    Department,
    Incident,
    IncidentCategory,
    Region,
    RegionPopulation,
)
from crime_intel.ingestion.incidents_csv import LOCAL_TIMEZONE
from crime_intel.synthetic.config import SOURCE as SYNTHETIC_SOURCE

MIN_DISPLAYED_COUNT = 5
DAYS_PER_YEAR = 365.25


class UnknownFilterError(Exception):
    """Le filtre désigne une catégorie ou un département qui n'existe pas."""


@dataclass(frozen=True)
class Period:
    """Jours de début et de fin, tous deux inclus."""

    start: date
    end: date

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    def one_year_earlier(self) -> Period:
        return Period(_one_year_earlier(self.start), _one_year_earlier(self.end))


@dataclass(frozen=True)
class Filters:
    period: Period
    category: str | None = None
    department: str | None = None


@dataclass(frozen=True)
class Option:
    code: str
    label: str


@dataclass(frozen=True)
class Metadata:
    """`first_day` et `last_day` sont vides quand la base ne contient aucun incident."""

    first_day: date | None
    last_day: date | None
    categories: list[Option]
    departments: list[Option]
    is_synthetic: bool


@dataclass(frozen=True)
class Summary:
    """`previous` décrit la même période un an plus tôt, si les données la couvrent."""

    period: Period
    incidents: int | None
    per_day: float | None
    unlocated: int | None
    previous_period: Period | None
    previous_incidents: int | None
    change_pct: float | None


@dataclass(frozen=True)
class CategoryCount:
    code: str
    label: str
    incidents: int | None
    share_pct: float | None
    change_pct: float | None


@dataclass(frozen=True)
class MonthCount:
    """`days` compte les jours du mois compris dans la période."""

    month: date
    days: int
    incidents: int | None
    per_day: float | None
    previous_per_day: float | None


@dataclass(frozen=True)
class DepartmentCount:
    code: str
    name: str
    region: str
    incidents: int | None
    area_km2: float
    per_km2: float | None


@dataclass(frozen=True)
class RegionCount:
    code: str
    name: str
    incidents: int | None
    population: int
    population_year: int
    yearly_per_100k: float | None


@dataclass(frozen=True)
class Areas:
    regions: list[RegionCount]
    departments: list[DepartmentCount]


def get_metadata(connection: Connection) -> Metadata:
    first, last = _data_bounds(connection)
    categories = connection.execute(
        select(IncidentCategory.code, IncidentCategory.label).order_by(IncidentCategory.label)
    )
    departments = connection.execute(
        select(Department.code, Department.name)
        .where(Department.id.in_(select(Incident.department_id)))
        .order_by(Department.name)
    )
    sources = connection.scalars(select(Incident.source).distinct()).all()
    return Metadata(
        first_day=first,
        last_day=last,
        categories=[Option(code, label) for code, label in categories],
        departments=[Option(code, name) for code, name in departments],
        is_synthetic=all(source == SYNTHETIC_SOURCE for source in sources),
    )


def check_filters(connection: Connection, filters: Filters) -> None:
    """Un code inconnu donnerait des zéros trompeurs : on le refuse."""
    if filters.category is not None and not connection.scalar(
        select(IncidentCategory.id).where(IncidentCategory.code == filters.category)
    ):
        raise UnknownFilterError("catégorie inconnue")
    if filters.department is not None and not connection.scalar(
        select(Department.id).where(Department.code == filters.department)
    ):
        raise UnknownFilterError("département inconnu")


def get_summary(connection: Connection, filters: Filters) -> Summary:
    previous = _previous_filters(connection, filters)
    count = _count(connection, filters)
    previous_count = _count(connection, previous) if previous else None
    unlocated = _count(connection, filters, Incident.location.is_(None))
    return Summary(
        period=filters.period,
        incidents=mask(count),
        per_day=_ratio(count, filters.period.days),
        unlocated=mask(unlocated),
        previous_period=previous.period if previous else None,
        previous_incidents=None if previous_count is None else mask(previous_count),
        change_pct=_change(count, filters, previous_count, previous),
    )


def get_categories(connection: Connection, filters: Filters) -> list[CategoryCount]:
    """Toutes les catégories restent visibles, même si l'une d'elles est filtrée."""
    filters = replace(filters, category=None)
    previous = _previous_filters(connection, filters)
    counts = _count_by(connection, Incident.category_id, filters)
    previous_counts = _count_by(connection, Incident.category_id, previous) if previous else {}
    total = sum(counts.values())

    results = [
        CategoryCount(
            code=code,
            label=label,
            incidents=mask(counts.get(category_id, 0)),
            share_pct=_ratio(100 * counts.get(category_id, 0), total, counts.get(category_id, 0)),
            change_pct=_change(
                counts.get(category_id, 0),
                filters,
                previous_counts.get(category_id, 0) if previous else None,
                previous,
            ),
        )
        for category_id, code, label in connection.execute(
            select(IncidentCategory.id, IncidentCategory.code, IncidentCategory.label)
        )
    ]
    return sorted(results, key=lambda item: (-(item.incidents or 0), item.label))


def get_monthly(connection: Connection, filters: Filters) -> list[MonthCount]:
    """Moyennes par jour : des mois de longueurs différentes restent comparables."""
    month = func.date_trunc("month", func.timezone(LOCAL_TIMEZONE.key, Incident.occurred_at))
    counts = {key.date(): count for key, count in _count_by(connection, month, filters).items()}
    previous = _previous_filters(connection, filters)
    previous_counts = (
        {key.date(): count for key, count in _count_by(connection, month, previous).items()}
        if previous
        else {}
    )

    results = []
    for first_day, days in _split_months(filters.period):
        count = counts.get(first_day, 0)
        previous_per_day = None
        if previous:
            previous_month = _one_year_earlier(first_day)
            previous_days = dict(_split_months(previous.period))[previous_month]
            previous_per_day = _ratio(previous_counts.get(previous_month, 0), previous_days)
        results.append(
            MonthCount(first_day, days, mask(count), _ratio(count, days), previous_per_day)
        )
    return results


def get_areas(connection: Connection, filters: Filters) -> Areas:
    """Compare les départements des régions couvertes, sans appliquer le filtre de département."""
    filters = replace(filters, department=None)
    counts = _count_by(connection, Incident.department_id, filters)
    covered_regions = (
        select(Department.region_id)
        .join(Incident, Incident.department_id == Department.id)
        .distinct()
    )
    area_km2 = func.ST_Area(cast(Department.geom, Geography)) / 1e6
    departments = []
    region_counts: dict[int, int] = {}
    for department_id, region_id, code, name, region, area in connection.execute(
        select(
            Department.id, Department.region_id, Department.code, Department.name,
            Region.name, area_km2,
        )
        .join(Region, Region.id == Department.region_id)
        .where(Department.region_id.in_(covered_regions))
    ):  # fmt: skip
        count = counts.get(department_id, 0)
        region_counts[region_id] = region_counts.get(region_id, 0) + count
        departments.append(
            DepartmentCount(code, name, region, mask(count), round(area, 1), _ratio(count, area))
        )
    departments.sort(key=lambda item: (-(item.incidents or 0), item.name))

    latest_population = (
        select(RegionPopulation)
        .ext(distinct_on(RegionPopulation.region_id))
        .order_by(RegionPopulation.region_id, RegionPopulation.year.desc())
        .subquery()
    )
    years = filters.period.days / DAYS_PER_YEAR
    regions = [
        RegionCount(
            code=code,
            name=name,
            incidents=mask(region_counts[region_id]),
            population=population,
            population_year=year,
            yearly_per_100k=_ratio(
                100_000 * region_counts[region_id], population * years, region_counts[region_id]
            ),
        )
        for region_id, code, name, population, year in connection.execute(
            select(
                Region.id, Region.code, Region.name,
                latest_population.c.population, latest_population.c.year,
            )
            .join(latest_population, latest_population.c.region_id == Region.id)
            .where(Region.id.in_(region_counts))
            .order_by(Region.name)
        )
    ]  # fmt: skip
    return Areas(regions=regions, departments=departments)


def mask(count: int) -> int | None:
    return None if 0 < count < MIN_DISPLAYED_COUNT else count


def _ratio(numerator: float, denominator: float, count: float | None = None) -> float | None:
    """Rapport arrondi, masqué si l'effectif `count` (par défaut le numérateur) l'est aussi."""
    shown = numerator if count is None else count
    if denominator == 0 or 0 < shown < MIN_DISPLAYED_COUNT:
        return None
    return round(numerator / denominator, 2)


def _change(
    count: int, filters: Filters, previous_count: int | None, previous: Filters | None
) -> float | None:
    """Évolution de la moyenne quotidienne, pour neutraliser les années bissextiles."""
    if previous is None or not previous_count or None in (mask(count), mask(previous_count)):
        return None
    per_day = count / filters.period.days
    previous_per_day = previous_count / previous.period.days
    return round(100 * (per_day / previous_per_day - 1), 1)


def _data_bounds(connection: Connection) -> tuple[date | None, date | None]:
    first, last = connection.execute(
        select(func.min(Incident.occurred_at), func.max(Incident.occurred_at))
    ).one()
    if first is None:
        return None, None
    return first.astimezone(LOCAL_TIMEZONE).date(), last.astimezone(LOCAL_TIMEZONE).date()


def _previous_filters(connection: Connection, filters: Filters) -> Filters | None:
    """Pas de comparaison avec une période que les données ne couvrent pas en entier."""
    first, _ = _data_bounds(connection)
    period = filters.period.one_year_earlier()
    return replace(filters, period=period) if first and period.start >= first else None


def filter_conditions(filters: Filters) -> list[ColumnElement[bool]]:
    start = datetime.combine(filters.period.start, time.min, LOCAL_TIMEZONE)
    end = datetime.combine(filters.period.end + timedelta(days=1), time.min, LOCAL_TIMEZONE)
    conditions = [Incident.occurred_at >= start, Incident.occurred_at < end]
    if filters.category is not None:
        category_id = select(IncidentCategory.id).where(IncidentCategory.code == filters.category)
        conditions.append(Incident.category_id == category_id.scalar_subquery())
    if filters.department is not None:
        department_id = select(Department.id).where(Department.code == filters.department)
        conditions.append(Incident.department_id == department_id.scalar_subquery())
    return conditions


def _count(connection: Connection, filters: Filters, *extra: ColumnElement[bool]) -> int:
    statement = select(func.count(Incident.id)).where(*filter_conditions(filters), *extra)
    return connection.scalar(statement) or 0


def _count_by(connection: Connection, key: Any, filters: Filters) -> dict[Any, int]:
    column = key.label("key")
    statement = (
        select(column, func.count(Incident.id)).where(*filter_conditions(filters)).group_by(column)
    )
    result: dict[Hashable, int] = {value: count for value, count in connection.execute(statement)}
    return result


def _split_months(period: Period) -> list[tuple[date, int]]:
    """Premier jour de chaque mois et nombre de jours couverts par la période."""
    months = []
    first_day = period.start.replace(day=1)
    while first_day <= period.end:
        next_month = (first_day + timedelta(days=31)).replace(day=1)
        covered = min(period.end + timedelta(days=1), next_month) - max(period.start, first_day)
        months.append((first_day, covered.days))
        first_day = next_month
    return months


def _one_year_earlier(day: date) -> date:
    try:
        return day.replace(year=day.year - 1)
    except ValueError:  # 29 février
        return day.replace(year=day.year - 1, day=28)
