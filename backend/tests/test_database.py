from pathlib import Path

import pandas as pd
import pytest
import shapely
from alembic import command
from sqlalchemy import Connection, Engine, func, insert, select, text
from sqlalchemy.exc import IntegrityError

from crime_intel.db.models import Department, Incident, IncidentCategory, Region
from crime_intel.db.seed import load_areas, load_categories, load_synthetic_incidents
from crime_intel.ingestion.reference import DepartmentRecord, RegionRecord
from crime_intel.settings import BACKEND_DIR
from tests.conftest import alembic_config

QUERIES = sorted((BACKEND_DIR / "sql").glob("*.sql"))

WEST = shapely.MultiPolygon([shapely.box(-17.5, 14.6, -17.4, 14.8)])
EAST = shapely.MultiPolygon([shapely.box(-17.4, 14.6, -17.3, 14.8)])


@pytest.fixture
def seeded(connection: Connection) -> Connection:
    """Une région, deux départements voisins et trois incidents, dont un sans position."""
    region = RegionRecord("R1", "SN01", "Région", shapely.MultiPolygon([WEST.union(EAST)]))
    departments = [
        DepartmentRecord("D1", "R1", "Ouest", WEST),
        DepartmentRecord("D2", "R1", "Est", EAST),
    ]
    incidents = pd.DataFrame(
        {
            "external_ref": ["A", "B", "C"],
            "category": ["theft", "fraud", "theft"],
            "occurred_at": pd.to_datetime(["2024-05-01T10:00Z"] * 3),
            "longitude": [-17.45, -17.35, None],
            "latitude": [14.7, 14.7, None],
            "location_precision": ["exact", "exact", "unknown"],
        }
    )
    load_areas(connection, [region], departments, {"SN01": 1000})
    load_categories(connection)
    load_synthetic_incidents(connection, incidents)
    return connection


def test_postgis_is_available(connection: Connection) -> None:
    assert connection.execute(text("SELECT postgis_version()")).scalar_one().startswith("3.")


def test_models_match_migrations(engine: Engine) -> None:
    command.check(alembic_config(engine))


def test_points_are_assigned_to_their_department(seeded: Connection) -> None:
    rows = seeded.execute(
        select(Incident.external_ref, Department.name)
        .outerjoin(Department, Department.id == Incident.department_id)
        .order_by(Incident.external_ref)
    )

    assert [tuple(row) for row in rows] == [("A", "Ouest"), ("B", "Est"), ("C", None)]


def test_reference_data_can_be_loaded_twice(seeded: Connection) -> None:
    region = RegionRecord("R1", "SN01", "Nouveau nom", WEST)
    load_areas(seeded, [region], [], {"SN01": 2000})
    load_categories(seeded)

    assert seeded.scalars(select(Region.name)).all() == ["Nouveau nom"]
    assert seeded.scalar(select(func.count()).select_from(IncidentCategory)) == 5


def test_duplicate_reference_is_rejected(seeded: Connection) -> None:
    row = seeded.execute(
        select(Incident.source, Incident.external_ref, Incident.category_id, Incident.occurred_at)
    ).first()
    assert row is not None

    with pytest.raises(IntegrityError, match="uq_incident_source_external_ref"):
        seeded.execute(insert(Incident).values(location_precision="unknown", **row._mapping))


def test_precision_must_match_location(seeded: Connection) -> None:
    with pytest.raises(IntegrityError, match="ck_incident_location_matches_precision"):
        seeded.execute(text("UPDATE incident SET location = NULL"))


def test_there_are_ten_queries() -> None:
    assert len(QUERIES) == 10


@pytest.mark.parametrize("path", QUERIES, ids=lambda path: path.stem)
def test_query_runs(seeded: Connection, path: Path) -> None:
    seeded.exec_driver_sql(path.read_text())
