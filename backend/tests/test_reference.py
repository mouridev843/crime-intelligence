import pytest

from crime_intel.ingestion.reference import (
    read_departments,
    read_region_population,
    read_regions,
)
from crime_intel.settings import settings

pytestmark = pytest.mark.skipif(
    not (settings.boundaries_file.exists() and settings.population_file.exists()),
    reason="fichiers HDX absents (voir le README)",
)


def test_boundaries_are_complete() -> None:
    region_codes = {region.code for region in read_regions(settings.boundaries_file)}
    departments = read_departments(settings.boundaries_file)

    assert len(region_codes) == 14
    assert len(departments) == 46
    assert "Keur Massar" in {department.name for department in departments}
    assert {department.region_code for department in departments} == region_codes


def test_every_region_has_a_population() -> None:
    population = read_region_population(settings.population_file)

    assert {r.source_code for r in read_regions(settings.boundaries_file)} == population.keys()
    assert min(population.values()) > 0
