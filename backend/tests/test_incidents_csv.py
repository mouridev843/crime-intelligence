from datetime import UTC, datetime

import pytest

from crime_intel.ingestion.incidents_csv import InvalidFileError, parse_incidents

CATEGORIES = {"theft": "theft", "vol": "theft"}
HEADER = "external_ref,category,occurred_at,longitude,latitude\n"


def messages(line: str) -> list[str]:
    return [issue.message for issue in parse_incidents((HEADER + line).encode(), CATEGORIES).issues]


def test_french_excel_file_is_cleaned() -> None:
    content = (
        "\ufeffExternal_Ref;Category;Occurred_At;Longitude;Latitude;Nom\n"
        " A ; VOL ;01/05/2024 18:30;-17,45;14,7;x\n;;;;;\n"
    )
    parsed = parse_incidents(content.encode(), CATEGORIES)

    assert parsed.issues == []
    assert parsed.total == 1
    assert parsed.ignored_columns == ["nom"]
    row = parsed.rows[0]
    assert (row.external_ref, row.category, row.row_number) == ("A", "theft", 2)
    assert (row.longitude, row.latitude) == (-17.45, 14.7)
    assert row.occurred_at == datetime(2024, 5, 1, 18, 30, tzinfo=UTC)


def test_offset_is_respected() -> None:
    line = "A,theft,2024-05-01T10:00+02:00,,"
    row = parse_incidents((HEADER + line).encode(), CATEGORIES).rows[0]

    assert row.occurred_at == datetime(2024, 5, 1, 8, 0, tzinfo=UTC)
    assert row.location_precision == "unknown"


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        (",theft,2024-05-01 10:00,,", ["référence manquante"]),
        ("A,x,2024-05-01 10:00,,", ["catégorie inconnue"]),
        ("A,theft,,,", ["date manquante"]),
        ("A,theft,2024-05-01,,", ["date invalide ou heure absente"]),
        ("A,theft,2024-02-31 10:00,,", ["date invalide"]),
        ("A,theft,2999-01-01 10:00,,", ["date dans le futur"]),
        ("A,theft,2024-05-01 10:00,nan,14", ["valeur hors de l'intervalle ±180"]),
        ("A,theft,2024-05-01 10:00,-17,95", ["valeur hors de l'intervalle ±90"]),
        ("A,theft,2024-05-01 10:00,-17,x", ["nombre invalide"]),
        ("A,theft,2024-05-01 10:00,-17,", ["une seule des deux coordonnées est renseignée"]),
        ("A,theft", ["nombre de colonnes incorrect"]),
        ("A,theft,2024-05-01 10:00,-17,14,trop", ["nombre de colonnes incorrect"]),
        (",,,,x", ["référence manquante", "catégorie manquante", "date manquante",
                   "nombre invalide", "une seule des deux coordonnées est renseignée"]),
    ],
)  # fmt: skip
def test_invalid_rows_are_explained(line: str, expected: list[str]) -> None:
    assert messages(line) == expected


def test_messages_never_quote_the_value() -> None:
    assert "Awa Ndiaye" not in " ".join(messages("A,Awa Ndiaye,Awa Ndiaye 10:00,Awa Ndiaye,1"))


def test_line_numbers_match_the_file_despite_blank_lines() -> None:
    parsed = parse_incidents((HEADER + "\n\nA,x,2024-05-01 10:00,,").encode(), CATEGORIES)

    assert parsed.issues[0].row_number == 4


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (b"", "colonnes manquantes"),
        (b"external_ref,category\n", "occurred_at, longitude, latitude"),
        ((HEADER + "é").encode("latin-1"), "UTF-8"),
        ((HEADER.strip() + ",category\n").encode(), "même nom"),
        ((HEADER + '"A,theft').encode(), "illisible"),
    ],
)
def test_unusable_files_are_refused(content: bytes, reason: str) -> None:
    with pytest.raises(InvalidFileError, match=reason):
        parse_incidents(content, CATEGORIES)
