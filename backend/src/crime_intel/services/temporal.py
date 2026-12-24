"""Profils temporels, avec les effectifs de 1 à 4 masqués."""

from dataclasses import dataclass
from datetime import date

import numpy as np
from sqlalchemy import Connection, Date, cast, extract, func, select

from crime_intel.analytics import temporal
from crime_intel.analytics.temporal import HOURS_PER_DAY, IntArray
from crime_intel.db.models import Incident
from crime_intel.ingestion.incidents_csv import LOCAL_TIMEZONE
from crime_intel.services.statistics import (
    Filters,
    Period,
    filter_conditions,
    mask,
    previous_filters,
)


@dataclass(frozen=True)
class Deviation:
    """Écart en pourcentage et marge d'erreur. `is_distinct` : la marge exclut zéro."""

    pct: float
    low_pct: float
    high_pct: float
    is_distinct: bool


@dataclass(frozen=True)
class TimeSlot:
    """`key` : heure (0-23), jour (1 = lundi) ou mois (1-12). `days` : jours observés."""

    key: int
    days: int
    incidents: int | None
    per_day: float | None
    deviation: Deviation | None


@dataclass(frozen=True)
class YearChange:
    """Évolution de la moyenne quotidienne par rapport à la même période un an plus tôt."""

    previous_period: Period
    deviation: Deviation


@dataclass(frozen=True)
class TemporalAnalysis:
    incidents: int | None
    hours: list[TimeSlot]
    weekdays: list[TimeSlot]
    months: list[TimeSlot]
    year_change: YearChange | None


def get_temporal_analysis(connection: Connection, filters: Filters) -> TemporalAnalysis:
    counts = _count_by_day_and_hour(connection, filters)
    profiles = temporal.build_profiles(filters.period.start, counts)
    return TemporalAnalysis(
        incidents=mask(int(counts.sum())),
        hours=[_to_time_slot(slot) for slot in profiles.hours],
        weekdays=[_to_time_slot(slot) for slot in profiles.weekdays],
        months=[_to_time_slot(slot) for slot in profiles.months],
        year_change=_compare_to_previous_year(connection, filters, counts),
    )


def _compare_to_previous_year(
    connection: Connection, filters: Filters, counts: IntArray
) -> YearChange | None:
    previous = previous_filters(connection, filters)
    if previous is None:
        return None
    previous_counts = _count_by_day_and_hour(connection, previous)
    total, previous_total = int(counts.sum()), int(previous_counts.sum())
    if mask(total) is None or not mask(previous_total):
        return None
    dispersion = max(
        temporal.daily_dispersion(selection.period.start, table.sum(axis=1))
        for selection, table in ((filters, counts), (previous, previous_counts))
    )
    deviation = _round(
        temporal.compare_periods(
            total, filters.period.days, previous_total, previous.period.days, dispersion
        )
    )
    return YearChange(previous.period, deviation) if deviation else None


def _count_by_day_and_hour(connection: Connection, filters: Filters) -> IntArray:
    """Une ligne par jour de la période, même sans incident."""
    local_time = func.timezone(LOCAL_TIMEZONE.key, Incident.occurred_at)
    cells = (
        select(cast(local_time, Date).label("day"), extract("hour", local_time).label("hour"))
        .where(*filter_conditions(filters))
        .subquery()
    )
    counts = np.zeros((filters.period.days, HOURS_PER_DAY), dtype=np.int64)
    day: date
    for day, hour, count in connection.execute(
        select(cells.c.day, cells.c.hour, func.count()).group_by(cells.c.day, cells.c.hour)
    ):
        counts[(day - filters.period.start).days, int(hour)] = count
    return counts


def _to_time_slot(slot: temporal.Slot) -> TimeSlot:
    if mask(slot.incidents) is None:
        return TimeSlot(slot.key, slot.days, None, None, None)
    per_day = round(slot.incidents / slot.days, 2)
    return TimeSlot(slot.key, slot.days, slot.incidents, per_day, _round(slot.deviation))


def _round(deviation: temporal.Deviation | None) -> Deviation | None:
    if deviation is None:
        return None
    return Deviation(
        pct=round(deviation.pct, 1),
        low_pct=round(deviation.low_pct, 1),
        high_pct=round(deviation.high_pct, 1),
        is_distinct=deviation.is_distinct,
    )
