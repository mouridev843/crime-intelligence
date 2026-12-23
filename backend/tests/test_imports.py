from pathlib import Path

import pytest
from sqlalchemy import Connection, func, select

from crime_intel.db.models import ImportBatch, ImportIssue, Incident
from crime_intel.services.imports import (
    AlreadyImportedError,
    import_incidents,
    list_imports,
    record_failure,
)

DIRTY = (Path(__file__).parent / "fixtures" / "incidents_dirty.csv").read_bytes()


def count(connection: Connection, model: type) -> int | None:
    return connection.scalar(select(func.count()).select_from(model))


def test_dirty_file_is_sorted_out(areas: Connection) -> None:
    report = import_incidents(areas, DIRTY, "dirty.csv", "test")

    accepted = areas.scalars(select(Incident.external_ref).order_by(Incident.external_ref)).all()
    rejected = {issue.row_number for issue in report.issues if issue.severity == "error"}
    warnings = [issue.row_number for issue in report.issues if issue.severity == "warning"]

    assert accepted == ["D-01", "D-02", "D-03", "D-13"]
    assert rejected == {5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16}
    assert warnings == [14]
    assert (report.total, report.accepted, report.rejected) == (15, 4, 11)


def test_history_matches_the_report(areas: Connection) -> None:
    report = import_incidents(areas, DIRTY, "dirty.csv", "test")
    batch = list_imports(areas)[0]

    assert batch["id"] == report.batch_id
    assert (batch["rows_total"], batch["rows_accepted"], batch["rows_rejected"]) == (15, 4, 11)
    assert count(areas, ImportIssue) == len(report.issues)


def test_same_file_is_refused(areas: Connection) -> None:
    import_incidents(areas, DIRTY, "dirty.csv", "test")

    with pytest.raises(AlreadyImportedError):
        import_incidents(areas, DIRTY, "autre-nom.csv", "test")


def test_known_reference_is_rejected_only_for_the_same_source(areas: Connection) -> None:
    import_incidents(areas, DIRTY, "dirty.csv", "test")

    same_source = import_incidents(areas, DIRTY + b"\n", "suite.csv", "test")
    other_source = import_incidents(areas, DIRTY + b"\n\n", "autre.csv", "autre")

    assert same_source.accepted == 0
    assert other_source.accepted == 4


def test_failed_file_can_be_retried(areas: Connection) -> None:
    record_failure(areas, DIRTY, "dirty.csv", "test", "raison")
    import_incidents(areas, DIRTY, "dirty.csv", "test")

    assert [batch["status"] for batch in list_imports(areas)] == ["completed", "failed"]
    assert count(areas, ImportBatch) == 2
