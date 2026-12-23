"""Import d'un fichier d'incidents et tenue de l'historique."""

import hashlib
from dataclasses import dataclass

from sqlalchemy import Connection, RowMapping, delete, func, insert, select, update
from sqlalchemy.orm import aliased

from crime_intel.db.models import Department, ImportBatch, ImportIssue, Incident, IncidentCategory
from crime_intel.ingestion.incidents_csv import IncidentRow, Issue, parse_incidents

PROBABLE_DUPLICATE_DISTANCE_M = 50


class AlreadyImportedError(Exception):
    """Le même contenu a déjà été importé."""


@dataclass(frozen=True)
class ImportReport:
    batch_id: int
    total: int
    accepted: int
    issues: list[Issue]
    ignored_columns: list[str]

    @property
    def rejected(self) -> int:
        return self.total - self.accepted


def import_incidents(
    connection: Connection, content: bytes, filename: str, source: str
) -> ImportReport:
    """Importe les lignes valides et consigne les autres.

    L'appelant gère la transaction : en cas d'exception, rien ne doit être conservé.
    """
    file_hash = _hash(content)
    previous = connection.scalar(
        select(ImportBatch.id).where(
            ImportBatch.file_hash == file_hash, ImportBatch.status == "completed"
        )
    )
    if previous is not None:
        raise AlreadyImportedError(f"fichier déjà importé (import n° {previous})")

    category_ids, spellings = _read_categories(connection)
    parsed = parse_incidents(content, spellings)
    rows, issues = _reject_known_references(connection, parsed.rows, source)
    issues = parsed.issues + issues

    batch_id = connection.execute(
        insert(ImportBatch)
        .values(source=source, filename=filename, file_hash=file_hash, status="completed")
        .returning(ImportBatch.id)
    ).scalar_one()

    if rows:
        connection.execute(insert(Incident), _to_values(rows, category_ids, batch_id, source))
        _assign_departments(connection, batch_id)
        row_numbers = {row.external_ref: row.row_number for row in rows}
        outside = _reject_points_outside_country(connection, batch_id, row_numbers)
        issues += outside
        issues += _find_probable_duplicates(connection, batch_id, row_numbers)
        accepted = len(rows) - len(outside)
    else:
        accepted = 0

    issues.sort(key=lambda issue: issue.row_number)
    if issues:
        connection.execute(
            insert(ImportIssue),
            [
                {
                    "batch_id": batch_id,
                    "row_number": issue.row_number,
                    "severity": issue.severity,
                    "field": issue.field,
                    "message": issue.message,
                }
                for issue in issues
            ],
        )
    connection.execute(
        update(ImportBatch)
        .where(ImportBatch.id == batch_id)
        .values(
            rows_total=parsed.total, rows_accepted=accepted, rows_rejected=parsed.total - accepted
        )
    )
    return ImportReport(batch_id, parsed.total, accepted, issues, parsed.ignored_columns)


def record_failure(
    connection: Connection, content: bytes, filename: str, source: str, reason: str
) -> None:
    """Garde une trace d'un fichier inexploitable."""
    connection.execute(
        insert(ImportBatch).values(
            source=source,
            filename=filename,
            file_hash=_hash(content),
            status="failed",
            failure_reason=reason,
        )
    )


def list_imports(connection: Connection, limit: int = 20) -> list[RowMapping]:
    """Derniers imports, du plus récent au plus ancien."""
    statement = select(ImportBatch.__table__).order_by(ImportBatch.id.desc()).limit(limit)
    return list(connection.execute(statement).mappings())


def _hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _read_categories(connection: Connection) -> tuple[dict[str, int], dict[str, str]]:
    """Identifiants par code, et écritures acceptées : le code ou le libellé français."""
    ids: dict[str, int] = {}
    spellings: dict[str, str] = {}
    for category_id, code, label in connection.execute(
        select(IncidentCategory.id, IncidentCategory.code, IncidentCategory.label)
    ):
        ids[code] = category_id
        spellings[code.casefold()] = code
        spellings[label.casefold()] = code
    return ids, spellings


def _reject_known_references(
    connection: Connection, rows: list[IncidentRow], source: str
) -> tuple[list[IncidentRow], list[Issue]]:
    known = set(connection.scalars(select(Incident.external_ref).where(Incident.source == source)))
    kept = [row for row in rows if row.external_ref not in known]
    issues = [
        Issue(row.row_number, "référence déjà importée pour cette source", "external_ref")
        for row in rows
        if row.external_ref in known
    ]
    return kept, issues


def _to_values(
    rows: list[IncidentRow], category_ids: dict[str, int], batch_id: int, source: str
) -> list[dict[str, object]]:
    return [
        {
            "source": source,
            "external_ref": row.external_ref,
            "category_id": category_ids[row.category],
            "import_batch_id": batch_id,
            "occurred_at": row.occurred_at,
            "location": None
            if row.longitude is None
            else f"SRID=4326;POINT({row.longitude} {row.latitude})",
            "location_precision": row.location_precision,
        }
        for row in rows
    ]


def _assign_departments(connection: Connection, batch_id: int) -> None:
    """PostGIS retrouve le département de chaque point.

    Sur une frontière commune, le plus petit identifiant est retenu : le résultat est stable.
    """
    department_id = (
        select(func.min(Department.id))
        .where(func.ST_Covers(Department.geom, Incident.location))
        .correlate(Incident)
        .scalar_subquery()
    )
    connection.execute(
        update(Incident)
        .where(Incident.import_batch_id == batch_id, Incident.location.is_not(None))
        .values(department_id=department_id)
    )


def _reject_points_outside_country(
    connection: Connection, batch_id: int, row_numbers: dict[str, int]
) -> list[Issue]:
    """Retire les points hors de tout département, souvent dus à des coordonnées inversées."""
    references = connection.scalars(
        delete(Incident)
        .where(
            Incident.import_batch_id == batch_id,
            Incident.location.is_not(None),
            Incident.department_id.is_(None),
        )
        .returning(Incident.external_ref)
    )
    return [
        Issue(row_numbers[reference], "position hors des départements du Sénégal", "longitude")
        for reference in references
    ]


def _find_probable_duplicates(
    connection: Connection, batch_id: int, row_numbers: dict[str, int]
) -> list[Issue]:
    """Signale les incidents de même catégorie, même heure et à moins de 50 m d'un autre.

    Ils restent importés : deux incidents réels peuvent se ressembler.
    """
    other = aliased(Incident)
    distance = func.ST_Distance(
        func.ST_Transform(Incident.location, 32628), func.ST_Transform(other.location, 32628)
    )
    references = connection.scalars(
        select(Incident.external_ref)
        .distinct()
        .join(
            other,
            (other.category_id == Incident.category_id)
            & (other.occurred_at == Incident.occurred_at)
            & (other.id < Incident.id),
        )
        .where(Incident.import_batch_id == batch_id, distance <= PROBABLE_DUPLICATE_DISTANCE_M)
    )
    return [
        Issue(
            row_numbers[reference],
            "doublon probable : même catégorie, même heure, même lieu",
            severity="warning",
        )
        for reference in references
    ]
