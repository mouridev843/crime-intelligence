"""Commandes d'import.

python -m crime_intel.cli import fichier.csv --source ma-source [--dry-run]
python -m crime_intel.cli history
"""

import argparse
import sys
from pathlib import Path

from sqlalchemy import Engine, create_engine

from crime_intel.ingestion.incidents_csv import InvalidFileError
from crime_intel.services.imports import (
    AlreadyImportedError,
    ImportReport,
    import_incidents,
    list_imports,
    record_failure,
)
from crime_intel.settings import settings

MAX_DISPLAYED_ISSUES = 20


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m crime_intel.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    import_parser = commands.add_parser("import", help="importe un CSV d'incidents")
    import_parser.add_argument("file", type=Path)
    import_parser.add_argument("--source", required=True, help="nom du fournisseur des données")
    import_parser.add_argument(
        "--dry-run", action="store_true", help="contrôle le fichier sans rien enregistrer"
    )
    commands.add_parser("history", help="affiche les derniers imports")
    args = parser.parse_args(arguments)

    engine = create_engine(settings.database_url)
    if args.command == "history":
        return _show_history(engine)
    return _import(engine, args.file, args.source, args.dry_run)


def _import(engine: Engine, path: Path, source: str, dry_run: bool) -> int:
    try:
        content = path.read_bytes()
    except OSError as error:
        print(f"Lecture impossible : {error.strerror}", file=sys.stderr)
        return 1

    try:
        with engine.connect() as connection:
            report = import_incidents(connection, content, path.name, source)
            if not dry_run:
                connection.commit()
    except AlreadyImportedError as error:
        print(f"Import refusé : {error}", file=sys.stderr)
        return 1
    except InvalidFileError as error:
        if not dry_run:
            with engine.begin() as connection:
                record_failure(connection, content, path.name, source, str(error))
        print(f"Import en échec : {error}", file=sys.stderr)
        return 1

    _show_report(report, dry_run)
    return 0


def _show_report(report: ImportReport, dry_run: bool) -> None:
    title = "Simulation, rien n'est enregistré" if dry_run else f"Import n° {report.batch_id}"
    print(f"{title} : {report.total} lignes")
    print(f"  acceptées : {report.accepted}")
    print(f"  rejetées  : {report.rejected}")
    if report.ignored_columns:
        print(f"  colonnes ignorées : {', '.join(report.ignored_columns)}")
    for issue in report.issues[:MAX_DISPLAYED_ISSUES]:
        kind = "REJET" if issue.severity == "error" else "ALERTE"
        field = f" [{issue.field}]" if issue.field else ""
        print(f"  ligne {issue.row_number:>5}  {kind:<6}{field} {issue.message}")
    if len(report.issues) > MAX_DISPLAYED_ISSUES:
        print(f"  … et {len(report.issues) - MAX_DISPLAYED_ISSUES} autres anomalies")


def _show_history(engine: Engine) -> int:
    with engine.connect() as connection:
        batches = list_imports(connection)
    if not batches:
        print("Aucun import.")
    for batch in batches:
        result = (
            f"{batch['rows_accepted']}/{batch['rows_total']} lignes acceptées"
            if batch["status"] == "completed"
            else f"échec : {batch['failure_reason']}"
        )
        print(
            f"n° {batch['id']}  {batch['created_at']:%Y-%m-%d %H:%M}  "
            f"{batch['source']}  {batch['filename']}  {result}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
