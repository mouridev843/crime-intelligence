"""Commande : python -m crime_intel.analytics

Confronte les profils aux poids connus du générateur, puis à des données sans aucun rythme.
"""

import argparse
from datetime import date

import numpy as np
import pandas as pd
import shapely
from scipy.stats import norm

from crime_intel.analytics.temporal import (
    HOURS_PER_DAY,
    FloatArray,
    IntArray,
    Profiles,
    Slot,
    build_profiles,
    compare_periods,
    daily_dispersion,
)
from crime_intel.synthetic import config
from crime_intel.synthetic.generator import generate

YEAR_START = date(2025, 1, 1)
PROFILE_NAMES = {"hours": "heures", "weekdays": "jours", "months": "mois"}
AREA = shapely.box(-17.50, 14.65, -17.20, 14.83)  # sans effet sur les dates


def main() -> None:
    parser = argparse.ArgumentParser(description="Contrôle les profils temporels.")
    parser.add_argument("--runs", type=int, default=100)
    args = parser.parse_args()
    _against_truth(args.runs)
    _against_noise(args.runs)


def _against_truth(runs: int) -> None:
    truth = _true_deviations()
    found = {name: np.zeros(len(values)) for name, values in truth.items()}
    wrong = dict.fromkeys(truth, 0)
    covered = dict.fromkeys(truth, 0)
    false_trends = 0
    for seed in range(runs):
        occurred_at = generate(AREA, seed=seed).incidents["occurred_at"]
        current = _count(occurred_at[occurred_at.dt.year == 2025], 365)
        previous = _count(occurred_at[occurred_at.dt.year == 2024], 366)
        profiles = build_profiles(YEAR_START, current)
        for name, values in truth.items():
            for index, (slot, true_pct) in enumerate(
                zip(_slots(profiles, name), values, strict=True)
            ):
                assert slot.deviation is not None
                found[name][index] += slot.deviation.is_distinct
                wrong[name] += slot.deviation.is_distinct and slot.deviation.pct * true_pct < 0
                covered[name] += slot.deviation.low_pct <= true_pct <= slot.deviation.high_pct
        dispersion = daily_dispersion(YEAR_START, current.sum(axis=1))
        change = compare_periods(int(current.sum()), 365, int(previous.sum()), 366, dispersion)
        false_trends += change is not None and change.is_distinct

    print(f"Rythmes connus du générateur, un an (≈ 6 000 incidents), {runs} tirages\n")
    for name, values in truth.items():
        first = 0 if name == "hours" else 1
        print(f"{PROFILE_NAMES[name]} : écart vrai -> part des tirages où il est détecté")
        for index, true_pct in enumerate(values):
            print(f"  {index + first:>2}  {true_pct:+6.1f} %  {found[name][index] / runs:5.0%}")
        checks = runs * len(values)
        print(
            f"  mauvais sens : {wrong[name]}/{checks}, vrai écart dans la marge : "
            f"{covered[name] / checks:.1%}"
        )
    print(f"\nFausse évolution entre 2024 et 2025 : {false_trends / runs:.0%} des tirages")


def _against_noise(runs: int) -> None:
    print(f"\nAucun rythme : part des {runs} tirages avec au moins un écart annoncé\n")
    print("  incidents/an  arrivée       heures  jours  mois")
    for total in (200, 1_000, 6_000):
        for bursts in (1, 5):
            alarms = dict.fromkeys(PROFILE_NAMES, 0)
            for seed in range(runs):
                rng = np.random.default_rng(seed)
                # Par vagues : chaque tirage compte pour `bursts` incidents à la même heure.
                cells = rng.integers(365 * HOURS_PER_DAY, size=total // bursts)
                counts = bursts * np.bincount(cells, minlength=365 * HOURS_PER_DAY)
                profiles = build_profiles(YEAR_START, counts.reshape(365, HOURS_PER_DAY))
                for name in alarms:
                    alarms[name] += any(
                        slot.deviation is not None and slot.deviation.is_distinct
                        for slot in _slots(profiles, name)
                    )
            kind = "isolés" if bursts == 1 else f"par {bursts}"
            print(
                f"  {total:>12}  {kind:<12}" + "".join(f"{n / runs:>7.0%}" for n in alarms.values())
            )


def _slots(profiles: Profiles, name: str) -> list[Slot]:
    slots: list[Slot] = getattr(profiles, name)
    return slots


def _count(occurred_at: pd.Series, days: int) -> IntArray:
    cells = (occurred_at.dt.day_of_year - 1) * HOURS_PER_DAY + occurred_at.dt.hour
    return np.bincount(cells, minlength=days * HOURS_PER_DAY).reshape(days, HOURS_PER_DAY)


def _true_deviations() -> dict[str, FloatArray]:
    """Écarts à la moyenne inscrits dans les paramètres du générateur, pour 2025."""
    edges = np.arange(HOURS_PER_DAY + 1)
    hours = np.zeros(HOURS_PER_DAY)
    for category, share in config.CATEGORY_SHARES.items():
        peak, spread = config.CATEGORY_HOURS[category]
        for turn in (-1, 0, 1):
            hours += share * np.diff(norm.cdf(edges + turn * HOURS_PER_DAY, peak, spread))

    days = np.arange("2025-01-01", "2026-01-01", dtype="datetime64[D]")
    weekday = (days.astype(np.int64) + 3) % 7  # le 1er janvier 1970 était un jeudi
    month = days.astype("datetime64[M]").astype(np.int64) % 12
    weights = np.array(config.WEEKDAY_WEIGHTS)[weekday] * np.array(config.MONTH_WEIGHTS)[month]
    by_weekday = np.bincount(weekday, weights) / np.bincount(weekday)
    by_month = np.bincount(month, weights) / np.bincount(month)
    return {
        "hours": 100 * (hours / hours.mean() - 1),
        "weekdays": 100 * (by_weekday / weights.mean() - 1),
        "months": 100 * (by_month / weights.mean() - 1),
    }


if __name__ == "__main__":
    main()
