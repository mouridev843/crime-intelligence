"""Lecture et validation d'un CSV d'incidents, sans accès à la base.

Les messages d'erreur ne citent jamais la valeur fautive : une colonne mal remplie
pourrait contenir une donnée personnelle, qui finirait enregistrée dans l'historique.
"""

import csv
import io
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from zoneinfo import ZoneInfo

LOCAL_TIMEZONE = ZoneInfo("Africa/Dakar")
REQUIRED_COLUMNS = ("external_ref", "category", "occurred_at", "longitude", "latitude")
OPTIONAL_COLUMNS = ("location_precision",)

Precision = Literal["exact", "approximate", "unknown"]


class InvalidFileError(Exception):
    """Le fichier entier est inexploitable."""


@dataclass(frozen=True)
class Issue:
    row_number: int
    message: str
    field: str | None = None
    severity: Literal["error", "warning"] = "error"


@dataclass(frozen=True)
class IncidentRow:
    row_number: int
    external_ref: str
    category: str
    occurred_at: datetime
    longitude: float | None
    latitude: float | None
    location_precision: Precision


@dataclass(frozen=True)
class ParsedFile:
    rows: list[IncidentRow]
    issues: list[Issue]
    total: int
    ignored_columns: list[str]


def parse_incidents(content: bytes, categories: Mapping[str, str]) -> ParsedFile:
    """Sépare les lignes valides des anomalies.

    `categories` associe chaque écriture acceptée, en minuscules, au code de la catégorie.
    """
    reader = _open_reader(content)
    rows: list[IncidentRow] = []
    issues: list[Issue] = []
    first_seen: dict[str, int] = {}
    total = 0

    try:
        for record in reader:
            # Excel laisse souvent des lignes de séparateurs vides en fin de fichier.
            if not any(record.values()):
                continue
            total += 1
            # Numéro de ligne dans le fichier, tel que l'affiche un éditeur de texte.
            number = reader.line_num
            # DictReader range les valeurs en trop sous None, et met None aux valeurs absentes.
            if None in record or None in record.values():
                issues.append(Issue(number, "nombre de colonnes incorrect"))
                continue

            values = {name: value.strip() for name, value in record.items()}
            parsed = _parse_row(number, values, categories)
            if isinstance(parsed, list):
                issues.extend(parsed)
            elif parsed.external_ref in first_seen:
                line = first_seen[parsed.external_ref]
                issues.append(Issue(number, f"doublon de la ligne {line}", "external_ref"))
            else:
                first_seen[parsed.external_ref] = number
                rows.append(parsed)
    except csv.Error as error:
        raise InvalidFileError(f"CSV illisible à la ligne {reader.line_num}") from error

    known = {*REQUIRED_COLUMNS, *OPTIONAL_COLUMNS}
    ignored = [name for name in reader.fieldnames or [] if name not in known]
    return ParsedFile(rows=rows, issues=issues, total=total, ignored_columns=ignored)


def _open_reader(content: bytes) -> csv.DictReader[str]:
    try:
        text = content.decode("utf-8-sig")  # accepte le marqueur ajouté par Excel
    except UnicodeDecodeError as error:
        raise InvalidFileError("le fichier n'est pas encodé en UTF-8") from error

    header = text.partition("\n")[0]
    # Excel en français sépare les colonnes par des points-virgules.
    delimiter = ";" if header.count(";") > header.count(",") else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    try:
        names = [name.strip().lower() for name in reader.fieldnames or []]
    except csv.Error as error:
        raise InvalidFileError("en-tête illisible") from error

    missing = [name for name in REQUIRED_COLUMNS if name not in names]
    if missing:
        raise InvalidFileError(f"colonnes manquantes : {', '.join(missing)}")
    if len(set(names)) != len(names):
        raise InvalidFileError("plusieurs colonnes portent le même nom")
    reader.fieldnames = names
    return reader


def _parse_row(
    number: int, values: dict[str, str], categories: Mapping[str, str]
) -> IncidentRow | list[Issue]:
    """Renvoie la ligne nettoyée, ou la liste complète de ses erreurs."""
    issues: list[Issue] = []

    def reject(field: str, message: str) -> None:
        issues.append(Issue(number, message, field))

    if not values["external_ref"]:
        reject("external_ref", "référence manquante")
    elif not values["external_ref"].isprintable():
        reject("external_ref", "caractères interdits")

    category = categories.get(values["category"].casefold())
    if category is None:
        reject(
            "category", "catégorie manquante" if not values["category"] else "catégorie inconnue"
        )

    occurred_at = None
    try:
        occurred_at = _parse_datetime(values["occurred_at"])
    except ValueError as error:
        reject("occurred_at", str(error))

    longitude = latitude = None
    try:
        longitude = _parse_coordinate(values["longitude"], limit=180)
    except ValueError as error:
        reject("longitude", str(error))
    try:
        latitude = _parse_coordinate(values["latitude"], limit=90)
    except ValueError as error:
        reject("latitude", str(error))
    if bool(values["longitude"]) != bool(values["latitude"]):
        reject("longitude", "une seule des deux coordonnées est renseignée")

    precision: Precision = "unknown"
    if values["longitude"]:
        match values.get("location_precision", ""):
            case "" | "exact":
                precision = "exact"
            case "approximate":
                precision = "approximate"
            case _:
                reject("location_precision", "précision incompatible avec une position renseignée")

    if issues or category is None or occurred_at is None:
        return issues
    return IncidentRow(
        row_number=number,
        external_ref=values["external_ref"],
        category=category,
        occurred_at=occurred_at,
        longitude=longitude,
        latitude=latitude,
        location_precision=precision,
    )


def _parse_datetime(value: str) -> datetime:
    """Accepte l'ISO 8601 et JJ/MM/AAAA HH:MM. Sans fuseau, l'heure est celle de Dakar."""
    if not value:
        raise ValueError("date manquante")
    # Compléter par minuit créerait un faux pic d'incidents à 0 h.
    if ":" not in value:
        raise ValueError("date invalide ou heure absente")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        try:
            parsed = datetime.strptime(value, "%d/%m/%Y %H:%M")
        except ValueError:
            raise ValueError("date invalide") from None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=LOCAL_TIMEZONE)
    if parsed > datetime.now(UTC):
        raise ValueError("date dans le futur")
    return parsed


def _parse_coordinate(value: str, limit: float) -> float | None:
    if not value:
        return None
    try:
        number = float(value.replace(",", "."))  # virgule décimale française
    except ValueError:
        raise ValueError("nombre invalide") from None
    if not -limit <= number <= limit:  # écarte aussi NaN
        raise ValueError(f"valeur hors de l'intervalle ±{limit:g}")
    return number
