"""Charge les données de référence et les incidents synthétiques.

Commande : python -m crime_intel.services.seed
"""

from geoalchemy2.shape import from_shape
from sqlalchemy import Connection, create_engine, delete, func, select
from sqlalchemy.dialects.postgresql import insert

from crime_intel.db.models import (
    Department,
    ImportBatch,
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
from crime_intel.services.imports import import_incidents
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


def load_synthetic_incidents(connection: Connection, content: bytes, filename: str) -> None:
    """Remplace les incidents synthétiques, et eux seuls, par ceux du fichier."""
    connection.execute(delete(Incident).where(Incident.source == SOURCE))
    connection.execute(delete(ImportBatch).where(ImportBatch.source == SOURCE))
    import_incidents(connection, content, filename, SOURCE)


def main() -> None:
    incidents = settings.incidents_file
    # Une seule transaction : tout est chargé, ou rien.
    with create_engine(settings.database_url).begin() as connection:
        load_areas(
            connection,
            read_regions(settings.boundaries_file),
            read_departments(settings.boundaries_file),
            read_region_population(settings.population_file),
        )
        load_categories(connection)
        load_synthetic_incidents(connection, incidents.read_bytes(), incidents.name)
        for model in (Region, Department, RegionPopulation, IncidentCategory, Incident):
            count = connection.scalar(select(func.count()).select_from(model))
            print(f"{model.__tablename__} : {count}")


if __name__ == "__main__":
    main()
