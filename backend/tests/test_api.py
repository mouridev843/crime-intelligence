from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection

from crime_intel.api.main import app, get_connection
from crime_intel.services.imports import import_incidents


def lines(prefix: str, count: int, category: str, day: str, position: str) -> str:
    return "".join(
        f"{prefix}{number},{category},{day}T{number:02d}:00Z,{position}\n"
        for number in range(count)
    )


# 2023 : 10 vols à l'ouest. 2024 : 20 vols à l'ouest, 3 fraudes à l'est, 6 vols sans position.
INCIDENTS = (
    "external_ref,category,occurred_at,longitude,latitude\n"
    + lines("A", 10, "theft", "2023-01-01", "-17.45,14.7")
    + lines("B", 20, "theft", "2024-01-31", "-17.45,14.7")
    + lines("C", 3, "fraud", "2024-02-10", "-17.35,14.7")
    + lines("D", 6, "theft", "2024-02-10", ",")
)
YEAR_2024 = {"start": "2024-01-01", "end": "2024-12-31"}


@pytest.fixture
def client(areas: Connection) -> Iterator[TestClient]:
    import_incidents(areas, INCIDENTS.encode(), "api.csv", "test")
    app.dependency_overrides[get_connection] = lambda: areas
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_metadata(client: TestClient) -> None:
    body = client.get("/api/metadata").json()

    assert (body["first_day"], body["last_day"]) == ("2023-01-01", "2024-02-10")
    assert [item["label"] for item in body["departments"]] == ["Est", "Ouest"]
    assert body["is_synthetic"] is False


def test_metadata_without_any_incident(areas: Connection) -> None:
    app.dependency_overrides[get_connection] = lambda: areas
    body = TestClient(app).get("/api/metadata").json()
    app.dependency_overrides.clear()

    assert body["first_day"] is None


def test_summary_compares_daily_averages(client: TestClient) -> None:
    body = client.get("/api/statistics/summary", params=YEAR_2024).json()

    assert (body["incidents"], body["previous_incidents"], body["unlocated"]) == (29, 10, 6)
    assert body["previous_period"] == {"start": "2023-01-01", "end": "2023-12-31"}
    # 29 incidents sur 366 jours contre 10 sur 365.
    assert body["change_pct"] == pytest.approx(189.2)


def test_no_comparison_when_previous_year_is_not_covered(client: TestClient) -> None:
    params = {"start": "2023-01-01", "end": "2023-12-31"}
    body = client.get("/api/statistics/summary", params=params).json()

    assert body["incidents"] == 10
    assert body["previous_period"] is None
    assert body["change_pct"] is None


def test_small_counts_are_masked_with_their_ratios(client: TestClient) -> None:
    categories = client.get("/api/statistics/categories", params=YEAR_2024).json()
    fraud = next(item for item in categories if item["code"] == "fraud")
    assault = next(item for item in categories if item["code"] == "assault")
    east = client.get("/api/statistics/areas", params=YEAR_2024).json()["departments"][1]

    assert (fraud["incidents"], fraud["share_pct"]) == (None, None)
    assert (assault["incidents"], assault["share_pct"]) == (0, 0)
    assert (east["name"], east["incidents"], east["per_km2"]) == ("Est", None, None)


def test_monthly_covers_empty_and_partial_months(client: TestClient) -> None:
    params = {"start": "2024-01-22", "end": "2024-03-31", "category": "theft"}
    months = client.get("/api/statistics/monthly", params=params).json()

    assert [(item["month"], item["days"], item["incidents"]) for item in months] == [
        ("2024-01-01", 10, 20),
        ("2024-02-01", 29, 6),
        ("2024-03-01", 31, 0),
    ]
    assert months[0]["per_day"] == 2


def test_department_filter(client: TestClient) -> None:
    west = next(
        item["code"]
        for item in client.get("/api/metadata").json()["departments"]
        if item["label"] == "Ouest"
    )
    params = YEAR_2024 | {"department": west}

    assert client.get("/api/statistics/summary", params=params).json()["incidents"] == 20
    assert len(client.get("/api/statistics/areas", params=params).json()["departments"]) == 2


def test_region_rate_is_yearly(client: TestClient) -> None:
    region = client.get("/api/statistics/areas", params=YEAR_2024).json()["regions"][0]

    assert region["incidents"] == 23
    assert region["yearly_per_100k"] == pytest.approx(2300 * 365.25 / 366, abs=0.1)


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"start": "2024-02-01", "end": "2024-01-01"},
        {"start": "0001-01-01", "end": "2024-01-01"},
        YEAR_2024 | {"category": "inconnue"},
        YEAR_2024 | {"department": "inconnu"},
    ],
)
def test_invalid_filters_are_refused(client: TestClient, params: dict[str, str]) -> None:
    assert client.get("/api/statistics/summary", params=params).status_code == 422


def test_leap_day_period(client: TestClient) -> None:
    params = {"start": "2024-02-29", "end": "2024-02-29"}

    assert client.get("/api/statistics/monthly", params=params).status_code == 200


def test_contours_are_simplified_geojson(client: TestClient) -> None:
    contours = client.get("/api/map/departments").json()

    assert [item["name"] for item in contours] == ["Est", "Ouest"]
    assert {item["geometry"]["type"] for item in contours} == {"MultiPolygon"}


def test_hexagons_hide_small_cells(client: TestClient) -> None:
    grid = client.get("/api/map/hexagons", params=YEAR_2024).json()

    # 20 vols au même point à l'ouest ; les 3 fraudes à l'est sont masquées.
    assert [item["incidents"] for item in grid["hexagons"]] == [20]
    assert grid["masked_cells"] == 1
    assert "-17.35" not in str(grid["hexagons"])


def test_hexagons_follow_filters(client: TestClient) -> None:
    grid = client.get("/api/map/hexagons", params=YEAR_2024 | {"category": "fraud"}).json()

    assert (grid["hexagons"], grid["masked_cells"]) == ([], 1)


@pytest.mark.parametrize(
    ("side_m", "status"), [("250", 200), ("500", 200), ("1000", 200), ("10", 422)]
)
def test_hexagon_side_is_restricted(client: TestClient, side_m: str, status: int) -> None:
    response = client.get("/api/map/hexagons", params=YEAR_2024 | {"side_m": side_m})

    assert response.status_code == status
    if status == 200:
        assert response.json()["side_m"] == int(side_m)


def test_clusters_are_summarized_without_positions(client: TestClient) -> None:
    body = client.get("/api/map/clusters", params=YEAR_2024 | {"method": "dbscan"}).json()

    # 20 vols au même point à l'ouest ; les 3 fraudes à l'est restent isolées.
    assert [(item["rank"], item["incidents"]) for item in body["clusters"]] == [(1, 20)]
    assert (body["analyzed"], body["excluded"]) == (23, 6)
    assert [-17.45, 14.7] not in body["clusters"][0]["geometry"]["coordinates"][0]
    assert body["parameters"][0] == {"label": "Rayon de voisinage", "value": 500, "unit": "m"}


def test_clusters_ignore_approximate_positions(areas: Connection, client: TestClient) -> None:
    rows = "".join(
        f"E{number},theft,2022-05-01T{number:02d}:00Z,-17.35,14.7,approximate\n"
        for number in range(20)
    )
    header = "external_ref,category,occurred_at,longitude,latitude,location_precision\n"
    import_incidents(areas, (header + rows).encode(), "approximate.csv", "test")
    params = {"start": "2022-01-01", "end": "2022-12-31"}
    body = client.get("/api/map/clusters", params=params).json()

    assert (body["clusters"], body["analyzed"], body["excluded"]) == ([], 0, 20)


@pytest.mark.parametrize("method", ["dbscan", "hdbscan", "kde"])
def test_clusters_without_any_incident(client: TestClient, method: str) -> None:
    params = {"start": "2020-01-01", "end": "2020-12-31", "method": method}
    response = client.get("/api/map/clusters", params=params)

    assert response.status_code == 200
    assert response.json()["clusters"] == []


def test_unknown_clustering_method_is_refused(client: TestClient) -> None:
    params = YEAR_2024 | {"method": "kmeans"}

    assert client.get("/api/map/clusters", params=params).status_code == 422


def test_temporal_profiles_mask_small_slots(client: TestClient) -> None:
    body = client.get("/api/statistics/temporal", params=YEAR_2024).json()

    # Le 31 janvier (mercredi) : 20 vols. Le 10 février (samedi) : 3 fraudes et 6 vols.
    assert [item["incidents"] for item in body["weekdays"]] == [0, 0, 20, 0, 0, 9, 0]
    assert [item["incidents"] for item in body["months"][:3]] == [20, 9, 0]
    # Chaque heure compte de 1 à 3 incidents : ni valeur, ni écart.
    assert body["hours"][0] == {
        "key": 0, "days": 366, "incidents": None, "per_day": None, "deviation": None,
    }  # fmt: skip
    assert (body["hours"][23]["incidents"], body["incidents"]) == (0, 29)


def test_temporal_change_uses_the_previous_year(client: TestClient) -> None:
    change = client.get("/api/statistics/temporal", params=YEAR_2024).json()["year_change"]

    assert change["previous_period"] == {"start": "2023-01-01", "end": "2023-12-31"}
    assert change["deviation"]["pct"] == pytest.approx(189.2)
    # 29 incidents contre 10, mais tous arrivés en trois jours : rien de concluant.
    assert change["deviation"]["is_distinct"] is False


def test_temporal_without_comparison_or_incident(client: TestClient) -> None:
    params = {"start": "2023-01-01", "end": "2023-12-31", "category": "burglary"}
    body = client.get("/api/statistics/temporal", params=params).json()

    assert (body["incidents"], body["year_change"]) == (0, None)
    assert body["hours"][0]["deviation"] is None


def test_temporal_single_day(client: TestClient) -> None:
    params = {"start": "2024-01-31", "end": "2024-01-31"}
    body = client.get("/api/statistics/temporal", params=params).json()

    # Un seul jour de semaine et un seul mois : aucune comparaison possible.
    assert [(item["key"], item["deviation"]) for item in body["weekdays"]] == [(3, None)]
