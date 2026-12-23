"""DBSCAN, HDBSCAN et KDE, avec une définition commune d'un regroupement.

Un regroupement est au moins deux fois plus dense que la moyenne de la zone étudiée. Pour
DBSCAN et KDE, sa densité doit aussi être improbable si les incidents étaient répartis au
hasard : sans ce test, les deux méthodes trouvent des regroupements dans du bruit pur.

Les positions sont en mètres, sur deux colonnes (x, y).
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from numpy.typing import NDArray
from scipy import ndimage
from scipy.stats import poisson
from sklearn.cluster import DBSCAN, HDBSCAN

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]

NOISE = -1  # même convention que scikit-learn

MIN_DENSITY_RATIO = 2.0
MIN_CLUSTER_SIZE = 10
FALSE_ALARM_RATE = 0.01  # partagé entre tous les points testés (correction de Bonferroni)

DBSCAN_RADIUS_M = 500.0
KDE_BANDWIDTH_M = 300.0
KDE_CELL_M = KDE_BANDWIDTH_M / 4
HDBSCAN_MIN_SHARE = 0.05
HDBSCAN_MIN_SIZE = 25

ELLIPSE_DEVIATIONS = 2.0  # contient environ 86 % d'un nuage gaussien
ELLIPSE_MIN_RADIUS_M = 100.0


class Method(StrEnum):
    DBSCAN = "dbscan"
    HDBSCAN = "hdbscan"
    KDE = "kde"


@dataclass(frozen=True)
class Parameter:
    label: str
    value: float
    unit: str


@dataclass(frozen=True)
class Clustering:
    """`labels` va de 0 (le plus gros regroupement) à n ; -1 désigne les incidents isolés."""

    labels: IntArray
    parameters: list[Parameter]


@dataclass(frozen=True)
class Ellipse:
    """Résumé d'un regroupement : aucun de ses points n'est une position réelle."""

    x: float
    y: float
    semi_major_m: float
    semi_minor_m: float
    angle_rad: float

    @property
    def area_m2(self) -> float:
        return float(np.pi * self.semi_major_m * self.semi_minor_m)

    def contour(self, vertices: int = 48) -> FloatArray:
        angles = np.linspace(0, 2 * np.pi, vertices, endpoint=False)
        along = self.semi_major_m * np.cos(angles)
        across = self.semi_minor_m * np.sin(angles)
        cos, sin = np.cos(self.angle_rad), np.sin(self.angle_rad)
        return np.column_stack(
            (self.x + along * cos - across * sin, self.y + along * sin + across * cos)
        )

    def contains(self, points: FloatArray) -> NDArray[np.bool_]:
        dx, dy = points[:, 0] - self.x, points[:, 1] - self.y
        cos, sin = np.cos(self.angle_rad), np.sin(self.angle_rad)
        along = (dx * cos + dy * sin) / self.semi_major_m
        across = (dy * cos - dx * sin) / self.semi_minor_m
        inside: NDArray[np.bool_] = along**2 + across**2 <= 1
        return inside


def find_clusters(points: FloatArray, area_m2: float, method: Method) -> Clustering:
    """Regroupe les incidents d'une zone de `area_m2` mètres carrés."""
    if area_m2 <= 0:
        raise ValueError("la surface étudiée doit être positive")
    algorithms: dict[Method, Callable[[FloatArray, float], Clustering]] = {
        Method.DBSCAN: _dbscan,
        Method.HDBSCAN: _hdbscan,
        Method.KDE: _kde,
    }
    result = algorithms[method](points, len(points) / area_m2)
    return Clustering(_rank_by_size(result.labels), result.parameters)


def fit_ellipse(points: FloatArray) -> Ellipse:
    """Ellipse centrée sur la moyenne, orientée selon l'étalement des points."""
    x, y = points.mean(axis=0)
    variances, axes = np.linalg.eigh(np.cov(points, rowvar=False, bias=True))
    # Des incidents tous au même endroit donneraient une ellipse vide.
    minor, major = np.maximum(
        ELLIPSE_DEVIATIONS * np.sqrt(np.maximum(variances, 0)), ELLIPSE_MIN_RADIUS_M
    )
    return Ellipse(
        float(x), float(y), float(major), float(minor), float(np.arctan2(axes[1, 1], axes[0, 1]))
    )


def density_ratio(points: FloatArray, ellipse: Ellipse, mean_density: float) -> float:
    """Densité du regroupement dans son ellipse, rapportée à la densité moyenne de la zone."""
    return float(ellipse.contains(points).sum() / ellipse.area_m2 / mean_density)


def _dbscan(points: FloatArray, mean_density: float) -> Clustering:
    expected = mean_density * np.pi * DBSCAN_RADIUS_M**2
    # + 1 : scikit-learn compte aussi le point central.
    min_samples = max(MIN_CLUSTER_SIZE, _unlikely_count(expected, len(points)) + 1)
    parameters = [
        Parameter("Rayon de voisinage", DBSCAN_RADIUS_M, "m"),
        Parameter("Incidents requis dans ce rayon", min_samples, ""),
    ]
    if len(points) < min_samples:
        return _nothing(points, parameters)
    model = DBSCAN(eps=DBSCAN_RADIUS_M, min_samples=min_samples)
    return Clustering(_drop_small(model.fit_predict(points)), parameters)


def _hdbscan(points: FloatArray, mean_density: float) -> Clustering:
    min_size = max(HDBSCAN_MIN_SIZE, int(np.ceil(HDBSCAN_MIN_SHARE * len(points))))
    parameters = [
        Parameter("Taille minimale", min_size, "incidents"),
        Parameter("Densité minimale", MIN_DENSITY_RATIO, "fois la moyenne"),
    ]
    if len(points) < min_size:
        return _nothing(points, parameters)
    labels = HDBSCAN(min_cluster_size=min_size, copy=True).fit_predict(points)
    # HDBSCAN compare les densités entre elles, sans seuil absolu : on l'ajoute ici.
    for label in range(labels.max() + 1):
        members = points[labels == label]
        if density_ratio(members, fit_ellipse(members), mean_density) < MIN_DENSITY_RATIO:
            labels[labels == label] = NOISE
    return Clustering(labels, parameters)


def _kde(points: FloatArray, mean_density: float) -> Clustering:
    """Lisse les incidents sur une grille, puis relie les cases voisines assez denses."""
    # Un noyau gaussien moyenne les incidents sur une surface équivalente à 4πh².
    kernel_area = 4 * np.pi * KDE_BANDWIDTH_M**2
    threshold = _unlikely_count(mean_density * kernel_area, len(points)) / kernel_area
    parameters = [
        Parameter("Rayon de lissage", KDE_BANDWIDTH_M, "m"),
        Parameter("Densité minimale", round(threshold * 1e6, 1), "incidents par km²"),
    ]
    if len(points) < MIN_CLUSTER_SIZE:
        return _nothing(points, parameters)
    margin = 4 * KDE_BANDWIDTH_M
    cells = ((points - points.min(axis=0) + margin) // KDE_CELL_M).astype(np.int64)
    grid = np.zeros(cells.max(axis=0) + int(margin / KDE_CELL_M) + 1, dtype=np.float32)
    np.add.at(grid, (cells[:, 0], cells[:, 1]), 1)
    density = (
        ndimage.gaussian_filter(grid, KDE_BANDWIDTH_M / KDE_CELL_M, mode="constant") / KDE_CELL_M**2
    )
    zones, _ = ndimage.label(density >= threshold, structure=np.ones((3, 3)))
    labels = zones[cells[:, 0], cells[:, 1]].astype(np.int64) - 1
    return Clustering(_drop_small(labels), parameters)


def _unlikely_count(expected: float, tests: int) -> int:
    """Plus petit effectif à la fois double de l'attendu et improbable par hasard."""
    if tests == 0:
        return MIN_CLUSTER_SIZE
    unlikely = int(poisson.isf(FALSE_ALARM_RATE / tests, expected)) + 1
    return max(unlikely, int(np.ceil(MIN_DENSITY_RATIO * expected)))


def _nothing(points: FloatArray, parameters: list[Parameter]) -> Clustering:
    return Clustering(np.full(len(points), NOISE, dtype=np.int64), parameters)


def _drop_small(labels: IntArray) -> IntArray:
    values, counts = np.unique(labels, return_counts=True)
    return np.where(np.isin(labels, values[counts < MIN_CLUSTER_SIZE]), NOISE, labels)


def _rank_by_size(labels: IntArray) -> IntArray:
    values, counts = np.unique(labels[labels != NOISE], return_counts=True)
    ranked = np.full(labels.shape, NOISE, dtype=np.int64)
    for rank, value in enumerate(values[np.argsort(-counts, kind="stable")]):
        ranked[labels == value] = rank
    return ranked
