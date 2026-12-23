"""Charge les données de référence et les incidents synthétiques.

Commande : python -m crime_intel.db.seed
"""

import pandas as pd
from geoalchemy2.shape import from_shape
from sqlalchemy import Connection, create_engine, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from crime_intel.db.models import (
    Department,
    Incident,
    IncidentCategory,
    Region,
    RegionPopulation,
)
from crime_intel.ingestion.reference import (
    POPULATION_SOURCE,
    POPULATION_YEAR,
    DepartmentRecord,
    RegionRecord,
    read_departments,
    read_region_population,
    read_regions,
)
from crime_intel.settings import settings
from crime_intel.synthetic.config import SOURCE

CATEGORY_LABELS = {
    "theft": "Vol",
    "assault": "Agression",
    "burglary": "Cambriolage",
    "fraud": "Escroquerie",
    "vandalism": "Vandalisme",
}


def load_areas(
    connection: Connection,
    regions: list[RegionRecord],
    departments: list[DepartmentRecord],
    population: dict[str, int],
) -> None:
    """Ajoute ou met à jour les zones : relancer la commande ne crée pas de doublon."""
    region_ids: dict[str, int] = {}
    for region in regions:
        values = {"name": region.name, "geom": from_shape(region.geometry, srid=4326)}
        region_id = connection.execute(
            insert(Region)
            .values(code=region.code, **values)
            .on_conflict_do_update(index_elements=["code"], set_=values)
            .returning(Region.id)
        ).scalar_one()
        region_ids[region.code] = region_id

        counted = {"population": population[region.source_code], "source": POPULATION_SOURCE}
        connection.execute(
            insert(RegionPopulation)
            .values(region_id=region_id, year=POPULATION_YEAR, **counted)
            .on_conflict_do_update(index_elements=["region_id", "year"], set_=counted)
        )

    for department in departments:
        details = {
            "region_id": region_ids[department.region_code],
            "name": department.name,
            "geom": from_shape(department.geometry, srid=4326),
        }
        connection.execute(
            insert(Department)
            .values(code=department.code, **details)
            .on_conflict_do_update(index_elements=["code"], set_=details)
        )


def load_categories(connection: Connection) -> None:
    for code, label in CATEGORY_LABELS.items():
        connection.execute(
            insert(IncidentCategory)
            .values(code=code, label=label)
            .on_conflict_do_update(index_elements=["code"], set_={"label": label})
        )


def load_synthetic_incidents(connection: Connection, incidents: pd.DataFrame) -> None:
    """Remplace les incidents synthétiques, et eux seuls."""
    category_ids = {
        code: category_id
        for code, category_id in connection.execute(
            select(IncidentCategory.code, IncidentCategory.id)
        )
    }
    rows = [
        {
            "source": SOURCE,
            "external_ref": row.external_ref,
            "category_id": category_ids[str(row.category)],
            "occurred_at": row.occurred_at,
            "location": None
            if pd.isna(row.longitude)
            else f"SRID=4326;POINT({row.longitude} {row.latitude})",
            "location_precision": row.location_precision,
        }
        for row in incidents.itertuples(index=False)
    ]
    connection.execute(delete(Incident).where(Incident.source == SOURCE))
    connection.execute(insert(Incident), rows)

    # PostGIS retrouve le département de chaque point. Sur une frontière commune,
    # le plus petit identifiant est retenu pour que le résultat soit stable.
    department_id = (
        select(func.min(Department.id))
        .where(func.ST_Covers(Department.geom, Incident.location))
        .correlate(Incident)
        .scalar_subquery()
    )
    connection.execute(
        update(Incident)
        .where(Incident.source == SOURCE, Incident.location.is_not(None))
        .values(department_id=department_id)
    )


def main() -> None:
    incidents = pd.read_csv(settings.incidents_file, parse_dates=["occurred_at"])
    # Une seule transaction : tout est chargé, ou rien.
    with create_engine(settings.database_url).begin() as connection:
        load_areas(
            connection,
            read_regions(settings.boundaries_file),
            read_departments(settings.boundaries_file),
            read_region_population(settings.population_file),
        )
        load_categories(connection)
        load_synthetic_incidents(connection, incidents)
        for model in (Region, Department, RegionPopulation, IncidentCategory, Incident):
            count = connection.scalar(select(func.count()).select_from(model))
            print(f"{model.__tablename__} : {count}")


if __name__ == "__main__":
    main()
