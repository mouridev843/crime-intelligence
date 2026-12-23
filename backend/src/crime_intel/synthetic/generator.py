"""Génère des incidents synthétiques et la vérité associée."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import shapely
from numpy.typing import NDArray
from pyproj import Transformer

from crime_intel.synthetic import config

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]

NOISE_LABEL = -1  # même convention que scikit-learn

# Les distances se calculent en mètres (UTM 28N), les positions s'exportent en degrés.
_TO_METERS = Transformer.from_crs("EPSG:4326", "EPSG:32628", always_xy=True)
_TO_DEGREES = Transformer.from_crs("EPSG:32628", "EPSG:4326", always_xy=True)


@dataclass(frozen=True)
class SyntheticDataset:
    """`truth` est séparé d'`incidents` pour que les algorithmes n'y aient jamais accès."""

    incidents: pd.DataFrame
    truth: pd.DataFrame


def generate(
    area: shapely.Polygon | shapely.MultiPolygon, count: int = 12_000, seed: int = 42
) -> SyntheticDataset:
    """Génère `count` incidents dans `area`, un contour en degrés (EPSG:4326).

    Une même graine et un même contour redonnent exactement les mêmes données.
    """
    if count < 1:
        raise ValueError("count doit être supérieur ou égal à 1")

    rng = np.random.default_rng(seed)
    labels = _sample_labels(rng, count)
    longitude, latitude = _sample_locations(rng, labels, project_to_meters(area))
    names = np.array(list(config.CATEGORY_SHARES), dtype=np.str_)
    categories = rng.choice(names, size=count, p=list(config.CATEGORY_SHARES.values()))
    occurred_at = _sample_dates(rng, count) + _sample_times(rng, categories)

    missing = rng.random(count) < config.MISSING_LOCATION_SHARE
    longitude[missing] = np.nan
    latitude[missing] = np.nan

    references = [f"SYN-{number:06d}" for number in range(1, count + 1)]
    incidents = pd.DataFrame(
        {
            "source": config.SOURCE,
            "external_ref": references,
            "category": categories,
            "occurred_at": occurred_at,
            "longitude": longitude.round(6),
            "latitude": latitude.round(6),
            "location_precision": np.where(missing, "unknown", "exact"),
        }
    )
    truth = pd.DataFrame({"external_ref": references, "cluster_id": labels})
    return SyntheticDataset(incidents=incidents, truth=truth)


def project_to_meters(area: shapely.Geometry) -> shapely.Geometry:
    """Projette un contour de degrés en mètres."""
    return shapely.transform(area, _TO_METERS.transform, interleaved=False)


def _sample_labels(rng: np.random.Generator, count: int) -> IntArray:
    """Attribue chaque incident à un regroupement ou au bruit de fond."""
    labels = [NOISE_LABEL, *range(len(config.HOTSPOTS))]
    hotspot_shares = [(1 - config.NOISE_SHARE) * spot.share for spot in config.HOTSPOTS]
    return rng.choice(labels, size=count, p=[config.NOISE_SHARE, *hotspot_shares])


def _sample_locations(
    rng: np.random.Generator, labels: IntArray, area: shapely.Geometry
) -> tuple[FloatArray, FloatArray]:
    """Tire des positions et recommence pour celles qui tombent hors de la zone."""
    shapely.prepare(area)
    min_x, min_y, max_x, max_y = area.bounds
    centers = np.column_stack(
        _TO_METERS.transform(
            [spot.longitude for spot in config.HOTSPOTS],
            [spot.latitude for spot in config.HOTSPOTS],
        )
    )
    spreads = np.array([spot.spread_m for spot in config.HOTSPOTS])

    points = np.empty((labels.size, 2))
    pending = np.arange(labels.size)
    while pending.size:
        pending_labels = labels[pending]
        is_noise = pending_labels == NOISE_LABEL
        clustered = pending_labels[~is_noise]

        draws = np.empty((pending.size, 2))
        draws[is_noise] = rng.uniform((min_x, min_y), (max_x, max_y), size=(is_noise.sum(), 2))
        draws[~is_noise] = rng.normal(centers[clustered], spreads[clustered, None])
        points[pending] = draws

        inside = shapely.contains_xy(area, draws[:, 0], draws[:, 1])
        pending = pending[~inside]

    longitude, latitude = _TO_DEGREES.transform(points[:, 0], points[:, 1])
    return longitude, latitude


def _sample_dates(rng: np.random.Generator, count: int) -> pd.DatetimeIndex:
    """Tire des jours selon les poids hebdomadaires et mensuels."""
    days = pd.date_range(config.START_DATE, config.END_DATE, freq="D", tz="UTC")
    weights = (
        np.array(config.WEEKDAY_WEIGHTS)[days.day_of_week]
        * np.array(config.MONTH_WEIGHTS)[days.month - 1]
    )
    return days[rng.choice(len(days), size=count, p=weights / weights.sum())]


def _sample_times(rng: np.random.Generator, categories: NDArray[np.str_]) -> pd.TimedeltaIndex:
    """Tire une heure autour du pic de chaque catégorie ; le modulo gère le passage à minuit."""
    peaks = np.array([config.CATEGORY_HOURS[category][0] for category in categories])
    spreads = np.array([config.CATEGORY_HOURS[category][1] for category in categories])
    minutes = np.floor(rng.normal(peaks, spreads) * 60) % (24 * 60)
    return pd.to_timedelta(minutes, unit="min")
