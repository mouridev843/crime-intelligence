"""Profils par heure, jour et mois, et comparaison de deux périodes.

Chaque écart est accompagné d'une marge d'erreur. Il est dit « distinct » quand sa marge ne
contient pas zéro. Deux précautions évitent de prendre du bruit pour un résultat :

- la marge s'élargit avec le nombre de créneaux comparés (correction de Bonferroni) : parmi
  24 heures, l'une paraît toujours un peu inhabituelle ;
- elle s'élargit aussi quand les incidents arrivent par vagues (surdispersion) : 30 incidents
  liés entre eux informent moins que 30 incidents indépendants.

Les effectifs sont un tableau de 24 colonnes (heures), avec une ligne par jour.
"""

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
from numpy.typing import NDArray
from scipy.stats import beta

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]

ERROR_RATE = 0.05
HOURS_PER_DAY = 24
_FIT_ITERATIONS = 20


@dataclass(frozen=True)
class Deviation:
    """Écart en pourcentage, et bornes de sa marge d'erreur."""

    pct: float
    low_pct: float
    high_pct: float

    @property
    def is_distinct(self) -> bool:
        return self.low_pct > 0 or self.high_pct < 0


@dataclass(frozen=True)
class Slot:
    """`key` : heure (0-23), jour (1 = lundi) ou mois (1-12). `days` : jours observés."""

    key: int
    days: int
    incidents: int
    deviation: Deviation | None


@dataclass(frozen=True)
class Profiles:
    hours: list[Slot]
    weekdays: list[Slot]
    months: list[Slot]


def build_profiles(start: date, counts: IntArray) -> Profiles:
    """Compare chaque créneau à la moyenne de la période, qui commence le jour `start`."""
    days = [start + timedelta(days=offset) for offset in range(len(counts))]
    weekdays = np.array([day.isoweekday() for day in days])
    months = np.array([day.month for day in days])
    daily = counts.sum(axis=1)
    dispersion = daily_dispersion(start, daily)
    hours = np.arange(HOURS_PER_DAY)
    return Profiles(
        hours=_profile(
            hours,
            counts.sum(axis=0),
            np.full(HOURS_PER_DAY, len(counts)),
            _hourly_dispersion(counts),
        ),
        weekdays=_daily_profile(weekdays, daily, dispersion),
        months=_daily_profile(months, daily, dispersion),
    )


def compare_periods(
    current: int, current_days: int, previous: int, previous_days: int, dispersion: float
) -> Deviation | None:
    """Évolution de la moyenne quotidienne entre deux périodes."""
    if previous == 0:
        return None
    low, high = _share_interval(current, current + previous, dispersion, ERROR_RATE)

    def change(share: float) -> float:
        if share == 1:
            return float("inf")
        return 100 * (share / (1 - share) * previous_days / current_days - 1)

    return Deviation(change(current / (current + previous)), change(low), change(high))


def daily_dispersion(start: date, daily: IntArray) -> float:
    """Variabilité d'un jour à l'autre, rapportée à celle du hasard pur (1).

    Le jour de la semaine et le mois sont d'abord neutralisés, sinon un vrai rythme
    hebdomadaire serait compté comme du bruit.
    """
    days = [start + timedelta(days=offset) for offset in range(len(daily))]
    weekday = np.array([day.weekday() for day in days])
    _, month = np.unique([day.year * 12 + day.month for day in days], return_inverse=True)
    expected = np.full(len(daily), daily.mean())
    for _ in range(_FIT_ITERATIONS):
        for group in (weekday, month):
            observed_sum = np.bincount(group, daily)
            expected_sum = np.bincount(group, expected)
            ratio = np.divide(
                observed_sum, expected_sum, out=np.zeros_like(expected_sum), where=expected_sum > 0
            )
            expected = expected * ratio[group]
    # Un mois ou un jour de semaine sans aucun incident n'apprend rien sur la variabilité.
    active = expected > 0
    freedom = active.sum() - len(np.unique(weekday[active])) - len(np.unique(month[active])) + 1
    return _dispersion(daily, expected, int(freedom))


def _hourly_dispersion(counts: IntArray) -> float:
    """Même mesure entre les heures d'une même journée."""
    active = counts[counts.sum(axis=1) > 0]
    if len(active) == 0:
        return 1.0
    expected = np.outer(active.sum(axis=1), active.sum(axis=0)) / active.sum()
    active_hours = int(np.count_nonzero(active.sum(axis=0)))
    return _dispersion(active, expected, (len(active) - 1) * (active_hours - 1))


def _dispersion(observed: IntArray, expected: FloatArray, freedom: int) -> float:
    if freedom <= 0:
        return 1.0
    known = expected > 0
    chi2 = ((observed[known] - expected[known]) ** 2 / expected[known]).sum()
    # Jamais moins que le hasard : une valeur inférieure à 1 est elle-même un hasard.
    return max(1.0, float(chi2 / freedom))


def _daily_profile(groups: IntArray, daily: IntArray, dispersion: float) -> list[Slot]:
    keys, index, days = np.unique(groups, return_inverse=True, return_counts=True)
    return _profile(keys, np.bincount(index, daily).astype(np.int64), days, dispersion)


def _profile(keys: IntArray, incidents: IntArray, days: IntArray, dispersion: float) -> list[Slot]:
    total = int(incidents.sum())
    slots = []
    for key, count, observed_days in zip(keys, incidents, days, strict=True):
        deviation = None
        if total > 0 and len(keys) > 1:
            expected_share = observed_days / days.sum()
            shares = (
                count / total,
                *_share_interval(int(count), total, dispersion, ERROR_RATE / len(keys)),
            )
            deviation = Deviation(*(float(100 * (share / expected_share - 1)) for share in shares))
        slots.append(Slot(int(key), int(observed_days), int(count), deviation))
    return slots


def _share_interval(
    count: int, total: int, dispersion: float, error_rate: float
) -> tuple[float, float]:
    """Intervalle de Clopper-Pearson sur des effectifs réduits par la surdispersion."""
    count_, rest = count / dispersion, (total - count) / dispersion
    low = beta.ppf(error_rate / 2, count_, rest + 1) if count else 0.0
    high = beta.ppf(1 - error_rate / 2, count_ + 1, rest) if rest else 1.0
    return float(low), float(high)
