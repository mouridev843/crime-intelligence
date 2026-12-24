from datetime import date

import numpy as np
import pytest

from crime_intel.analytics.temporal import (
    HOURS_PER_DAY,
    IntArray,
    Slot,
    build_profiles,
    compare_periods,
    daily_dispersion,
)

START = date(2025, 1, 1)  # mercredi


def draw(weights: np.typing.ArrayLike, seed: int = 0, days: int = 365) -> IntArray:
    """Incidents indépendants ; `weights` est l'attendu par jour et par heure."""
    shape = (days, HOURS_PER_DAY)
    return np.random.default_rng(seed).poisson(np.broadcast_to(np.asarray(weights), shape))


def distinct(slots: list[Slot]) -> dict[int, bool]:
    """Créneaux distincts, avec le sens de leur écart (vrai : au-dessus de la moyenne)."""
    return {
        slot.key: slot.deviation.pct > 0
        for slot in slots
        if slot.deviation is not None and slot.deviation.is_distinct
    }


def test_real_rhythm_is_detected() -> None:
    hourly = np.full(HOURS_PER_DAY, 0.5)
    hourly[20], hourly[6] = 1.0, 0.1

    assert distinct(build_profiles(START, draw(hourly)).hours) == {6: False, 20: True}


def test_no_rhythm_rarely_raises_an_alarm() -> None:
    alarms = np.zeros(3)
    for seed in range(100):
        profiles = build_profiles(START, draw(0.3, seed))
        alarms += [
            bool(distinct(slots)) for slots in (profiles.hours, profiles.weekdays, profiles.months)
        ]

    assert np.all(alarms <= 12)  # 5 attendus sur 100


def test_bursts_widen_the_margin() -> None:
    single = draw(0.5)
    bursts = 5 * draw(0.1)
    margins = []
    for counts in (single, bursts):
        deviation = build_profiles(START, counts).weekdays[0].deviation
        assert deviation is not None
        margins.append(deviation.high_pct - deviation.low_pct)

    assert daily_dispersion(START, single.sum(axis=1)) == pytest.approx(1, abs=0.2)
    assert daily_dispersion(START, bursts.sum(axis=1)) == pytest.approx(5, rel=0.25)
    assert margins[1] > 1.8 * margins[0]


def test_weekly_rhythm_is_not_mistaken_for_dispersion() -> None:
    weekday = (np.arange(365) + 2) % 7
    counts = draw(np.where(weekday >= 5, 2.0, 0.5)[:, None])

    assert daily_dispersion(START, counts.sum(axis=1)) == pytest.approx(1, abs=0.2)
    assert distinct(build_profiles(START, counts).weekdays) == {
        1: False, 2: False, 3: False, 4: False, 5: False, 6: True, 7: True,
    }  # fmt: skip


def test_short_months_are_compared_per_day() -> None:
    profiles = build_profiles(START, np.ones((365, HOURS_PER_DAY), dtype=np.int64))

    assert [slot.days for slot in profiles.months[:2]] == [31, 28]
    for slot in profiles.months + profiles.weekdays:
        assert slot.deviation is not None
        assert slot.deviation.pct == pytest.approx(0)


def test_no_incident_gives_no_deviation() -> None:
    profiles = build_profiles(START, np.zeros((10, HOURS_PER_DAY), dtype=np.int64))

    assert all(slot.deviation is None for slot in profiles.hours + profiles.weekdays)


def test_period_comparison() -> None:
    stable = compare_periods(1_000, 365, 1_000, 366, dispersion=1)
    rising = compare_periods(1_300, 365, 1_000, 365, dispersion=1)
    clustered = compare_periods(1_300, 365, 1_000, 365, dispersion=30)

    assert stable is not None and not stable.is_distinct
    assert rising is not None and rising.is_distinct
    assert rising.pct == pytest.approx(30)
    assert clustered is not None and not clustered.is_distinct
    assert compare_periods(10, 365, 0, 365, dispersion=1) is None
