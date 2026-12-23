"""Paramètres du générateur.

Tout est arbitraire : les positions, les volumes et les horaires ne décrivent
aucune réalité observée à Dakar.
"""

from dataclasses import dataclass

SOURCE = "synthetic-v1"
START_DATE = "2024-01-01"
END_DATE = "2025-12-31"

NOISE_SHARE = 0.40
MISSING_LOCATION_SHARE = 0.03


@dataclass(frozen=True)
class Hotspot:
    """Regroupement gaussien : centre, écart-type en mètres et part des incidents groupés."""

    longitude: float
    latitude: float
    spread_m: float
    share: float


# Densités volontairement différentes, pour comparer DBSCAN et HDBSCAN en phase 6.
HOTSPOTS: tuple[Hotspot, ...] = (
    Hotspot(-17.445, 14.690, 250, 0.25),
    Hotspot(-17.460, 14.735, 500, 0.20),
    Hotspot(-17.390, 14.765, 400, 0.25),
    Hotspot(-17.320, 14.775, 900, 0.20),
    Hotspot(-17.270, 14.735, 350, 0.10),
)

# Contour simplifié et approximatif de la presqu'île (longitude, latitude).
# À remplacer par les limites administratives en phase 2.
STUDY_AREA: tuple[tuple[float, float], ...] = (
    (-17.435, 14.665),
    (-17.470, 14.690),
    (-17.490, 14.712),
    (-17.515, 14.742),
    (-17.470, 14.755),
    (-17.430, 14.770),
    (-17.390, 14.785),
    (-17.330, 14.803),
    (-17.250, 14.830),
    (-17.225, 14.780),
    (-17.260, 14.720),
    (-17.320, 14.738),
    (-17.370, 14.750),
    (-17.425, 14.722),
    (-17.430, 14.690),
)

CATEGORY_SHARES: dict[str, float] = {
    "theft": 0.42,
    "assault": 0.18,
    "burglary": 0.16,
    "fraud": 0.14,
    "vandalism": 0.10,
}

# Heure la plus probable et dispersion (en heures) pour chaque catégorie.
CATEGORY_HOURS: dict[str, tuple[float, float]] = {
    "theft": (18.0, 4.0),
    "assault": (22.0, 3.0),
    "burglary": (3.0, 3.0),
    "fraud": (12.0, 3.0),
    "vandalism": (0.0, 3.5),
}

# Du lundi au dimanche, puis de janvier à décembre.
WEEKDAY_WEIGHTS: tuple[float, ...] = (1.0, 0.95, 0.95, 1.0, 1.15, 1.30, 1.10)
MONTH_WEIGHTS: tuple[float, ...] = (
    1.00, 0.95, 1.00, 1.00, 1.00, 1.05, 1.10, 1.15, 1.05, 1.00, 1.00, 1.20,
)  # fmt: skip
