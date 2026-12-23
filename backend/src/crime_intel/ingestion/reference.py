"""Lecture des données de référence HDX : limites administratives et population."""

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import shapely
from shapely.geometry import shape

POPULATION_YEAR = 2022
POPULATION_SOURCE = "ANSD, projections 2022 (OCHA COD-PS)"


@dataclass(frozen=True)
class RegionRecord:
    code: str
    source_code: str  # ancien code (SN01), utilisé par le fichier de population
    name: str
    geometry: shapely.MultiPolygon


@dataclass(frozen=True)
class DepartmentRecord:
    code: str
    region_code: str
    name: str
    geometry: shapely.MultiPolygon


def read_regions(archive: Path) -> list[RegionRecord]:
    return [
        RegionRecord(
            code=properties["adm1_pcode"],
            source_code=properties["adm1_srcid"],
            name=properties["adm1_name"],
            geometry=geometry,
        )
        for properties, geometry in _read_features(archive, "sen_admin1.geojson")
    ]


def read_departments(archive: Path) -> list[DepartmentRecord]:
    return [
        DepartmentRecord(
            code=properties["adm2_pcode"],
            region_code=properties["adm1_pcode"],
            name=properties["adm2_name"],
            geometry=geometry,
        )
        for properties, geometry in _read_features(archive, "sen_admin2.geojson")
    ]


def read_region_population(workbook: Path) -> dict[str, int]:
    """Population totale par région, indexée par l'ancien code (SN01, SN02…)."""
    sheet = pd.read_excel(workbook, sheet_name=f"sen_admpop_adm1_{POPULATION_YEAR}")
    return {
        str(code): int(total)
        for code, total in zip(sheet["ADM1_PCODE"], sheet["T_TL"], strict=True)
    }


def _read_features(archive: Path, member: str) -> list[tuple[dict[str, str], shapely.MultiPolygon]]:
    """Lit un GeoJSON directement dans l'archive, sans l'extraire."""
    with zipfile.ZipFile(archive) as file:
        collection = json.loads(file.read(member))
    return [(item["properties"], shape(item["geometry"])) for item in collection["features"]]
