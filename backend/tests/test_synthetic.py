import numpy as np
import pandas as pd
import pytest
import shapely
from pyproj import Transformer

from crime_intel.synthetic import config
from crime_intel.synthetic.generator import (
    NOISE_LABEL,
    SyntheticDataset,
    generate,
    project_to_meters,
)

AREA = shapely.box(-17.50, 14.65, -17.20, 14.83)


@pytest.fixture(scope="module")
def dataset() -> SyntheticDataset:
    return generate(AREA, count=12_000, seed=42)


def test_same_seed_gives_same_data(dataset: SyntheticDataset) -> None:
    again = generate(AREA, count=12_000, seed=42)

    pd.testing.assert_frame_equal(dataset.incidents, again.incidents)
    pd.testing.assert_frame_equal(dataset.truth, again.truth)


def test_other_seed_gives_other_data(dataset: SyntheticDataset) -> None:
    assert not dataset.incidents.equals(generate(AREA, count=12_000, seed=7).incidents)


def test_truth_matches_incidents_without_leaking(dataset: SyntheticDataset) -> None:
    assert dataset.incidents["external_ref"].is_unique
    assert dataset.incidents["external_ref"].equals(dataset.truth["external_ref"])
    assert "cluster_id" not in dataset.incidents.columns


def test_shares_are_respected(dataset: SyntheticDataset) -> None:
    noise = (dataset.truth["cluster_id"] == NOISE_LABEL).mean()
    missing = dataset.incidents["longitude"].isna().mean()

    assert noise == pytest.approx(config.NOISE_SHARE, abs=0.02)
    assert missing == pytest.approx(config.MISSING_LOCATION_SHARE, abs=0.01)


def test_locations_are_inside_study_area(dataset: SyntheticDataset) -> None:
    located = dataset.incidents.dropna(subset=["longitude"])
    to_meters = Transformer.from_crs("EPSG:4326", "EPSG:32628", always_xy=True)
    x, y = to_meters.transform(located["longitude"].to_numpy(), located["latitude"].to_numpy())

    # Marge d'un mètre : les coordonnées exportées sont arrondies à six décimales.
    assert np.all(shapely.contains_xy(project_to_meters(AREA).buffer(1), x, y))


def test_dates_are_utc_and_in_range(dataset: SyntheticDataset) -> None:
    occurred_at = dataset.incidents["occurred_at"]

    assert str(occurred_at.dt.tz) == "UTC"
    assert occurred_at.min() >= pd.Timestamp(config.START_DATE, tz="UTC")
    assert occurred_at.max() < pd.Timestamp(config.END_DATE, tz="UTC") + pd.Timedelta(days=1)


def test_count_must_be_positive() -> None:
    with pytest.raises(ValueError):
        generate(AREA, count=0)
