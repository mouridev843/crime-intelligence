import numpy as np
import pytest

from crime_intel.ml.clustering import (
    NOISE,
    FloatArray,
    IntArray,
    Method,
    find_clusters,
    fit_ellipse,
)
from crime_intel.ml.evaluation import evaluate

SIDE_M = 20_000
AREA_M2 = float(SIDE_M**2)
CENTERS = np.array([(5_000, 5_000), (14_000, 6_000), (9_000, 15_000)])
SPREADS = np.array([250, 500, 800])


def uniform(count: int, seed: int) -> FloatArray:
    return np.random.default_rng(seed).uniform(0, SIDE_M, (count, 2))


def scene(per_cluster: int, noise: int, seed: int = 0) -> tuple[FloatArray, IntArray]:
    """Trois nuages gaussiens de densités différentes, sur un bruit uniforme."""
    rng = np.random.default_rng(seed)
    truth = np.concatenate([np.repeat([0, 1, 2], per_cluster), np.full(noise, NOISE)])
    grouped = rng.normal(CENTERS[truth[truth >= 0]], SPREADS[truth[truth >= 0], None])
    return np.vstack([grouped, uniform(noise, seed)]), truth


@pytest.mark.parametrize("method", Method)
def test_known_clusters_are_recovered(method: Method) -> None:
    points, truth = scene(per_cluster=500, noise=1_000)
    result = evaluate(find_clusters(points, AREA_M2, method).labels, truth)

    assert (result.found, result.recovered) == (3, 3)
    # HDBSCAN absorbe plus de bruit voisin que les deux autres méthodes.
    assert result.precision > (0.8 if method is Method.HDBSCAN else 0.9)
    assert result.recall > 0.9


@pytest.mark.parametrize("method", Method)
@pytest.mark.parametrize("count", [300, 1_500, 6_000])
def test_nothing_is_found_in_pure_noise(method: Method, count: int) -> None:
    for seed in range(3):
        assert np.all(find_clusters(uniform(count, seed), AREA_M2, method).labels == NOISE)


@pytest.mark.parametrize("method", Method)
@pytest.mark.parametrize("count", [0, 1, 9])
def test_too_few_incidents_give_no_cluster(method: Method, count: int) -> None:
    labels = find_clusters(uniform(count, 0), AREA_M2, method).labels

    assert labels.tolist() == [NOISE] * count


@pytest.mark.parametrize("method", Method)
def test_clusters_are_ranked_by_size(method: Method) -> None:
    rng = np.random.default_rng(0)
    points = np.vstack(
        [rng.normal(CENTERS[0], 300, (200, 2)), rng.normal(CENTERS[1], 300, (400, 2))]
    )
    labels = find_clusters(points, AREA_M2, method).labels

    assert labels[300] == 0
    assert labels[:200].max() == 1


def test_area_must_be_positive() -> None:
    with pytest.raises(ValueError):
        find_clusters(uniform(20, 0), 0, Method.KDE)


def test_ellipse_follows_the_spread_of_points() -> None:
    points = np.random.default_rng(0).normal((1_000, 2_000), (900, 300), (5_000, 2))
    ellipse = fit_ellipse(points)

    assert (ellipse.x, ellipse.y) == pytest.approx((1_000, 2_000), abs=50)
    assert (ellipse.semi_major_m, ellipse.semi_minor_m) == pytest.approx((1_800, 600), rel=0.05)
    assert abs(np.sin(ellipse.angle_rad)) < 0.05
    assert ellipse.contains(points).mean() == pytest.approx(0.86, abs=0.02)
    assert np.ptp(ellipse.contour(), axis=0) == pytest.approx((3_600, 1_200), rel=0.05)


def test_ellipse_of_identical_points_is_a_small_circle() -> None:
    ellipse = fit_ellipse(np.full((20, 2), 500.0))

    assert (ellipse.semi_major_m, ellipse.semi_minor_m) == (100, 100)


def test_evaluation_against_truth() -> None:
    truth = np.array([0, 0, 0, 0, 1, 1, NOISE, NOISE])
    result = evaluate(np.array([5, 5, 5, NOISE, NOISE, NOISE, 5, NOISE]), truth)

    # Le groupe 0 partage 3 incidents sur 5 avec le groupe trouvé ; le groupe 1 est manqué.
    assert (result.expected, result.found, result.recovered) == (2, 1, 1)
    assert (result.precision, result.recall) == (0.75, 0.5)
    assert evaluate(truth, truth).adjusted_rand == 1
