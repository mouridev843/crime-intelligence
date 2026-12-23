"""Commande : python -m crime_intel.ml

Compare les trois méthodes sur des jeux synthétiques neufs, puis sur du bruit pur. Les graines
par défaut diffèrent de celles qui ont servi à choisir les paramètres (42, 7 et 99).
"""

import argparse

import numpy as np
import pandas as pd
import shapely

from crime_intel.ingestion.reference import read_regions
from crime_intel.ml.clustering import FloatArray, IntArray, Method, find_clusters
from crime_intel.ml.evaluation import evaluate
from crime_intel.settings import settings
from crime_intel.synthetic.__main__ import STUDY_REGION
from crime_intel.synthetic.config import NOISE_SHARE
from crime_intel.synthetic.generator import NOISE_LABEL, generate, project_to_meters

SAMPLES = ("2 ans", "1 an", "1 an, vandalisme", "1 mois")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare les méthodes à la vérité connue.")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    args = parser.parse_args()

    area = next(
        region.geometry
        for region in read_regions(settings.boundaries_file)
        if region.name == STUDY_REGION
    )
    area_m2 = project_to_meters(area).area
    rows = []
    for seed in args.seeds:
        # Le bruit seul garde le volume qu'il a dans le jeu complet.
        for sample, points, truth in _samples(area, seed):
            for method in Method:
                result = evaluate(find_clusters(points, area_m2, method).labels, truth)
                noise_only = points[truth == NOISE_LABEL]
                false_alarms = find_clusters(noise_only, area_m2, method).labels.max() + 1
                rows.append(
                    {
                        "Échantillon": sample,
                        "Méthode": method.value,
                        "Incidents": len(points),
                        "Trouvés": result.found,
                        f"Retrouvés sur {result.expected}": result.recovered,
                        "Précision": result.precision,
                        "Rappel": result.recall,
                        "Rand ajusté": result.adjusted_rand,
                        "Trouvés dans le bruit seul": false_alarms,
                    }
                )
    table = pd.DataFrame(rows).groupby(["Échantillon", "Méthode"], sort=False).mean()
    print(f"Moyennes sur les graines {args.seeds} ; bruit : {NOISE_SHARE:.0%} des incidents.\n")
    print(table.round(2).to_string())


def _samples(area: shapely.Geometry, seed: int) -> list[tuple[str, FloatArray, IntArray]]:
    dataset = generate(area, seed=seed)
    incidents = dataset.incidents
    located = incidents["longitude"].notna()
    last_year = incidents["occurred_at"].dt.year == incidents["occurred_at"].dt.year.max()
    masks = (
        located,
        located & last_year,
        located & last_year & (incidents["category"] == "vandalism"),
        located & last_year & (incidents["occurred_at"].dt.month == 3),
    )
    truth = dataset.truth["cluster_id"].to_numpy(dtype=np.int64)
    return [
        (name, _to_meters(incidents[mask]), truth[mask.to_numpy()])
        for name, mask in zip(SAMPLES, masks, strict=True)
    ]


def _to_meters(incidents: pd.DataFrame) -> FloatArray:
    points = shapely.points(incidents["longitude"], incidents["latitude"])
    coordinates: FloatArray = shapely.get_coordinates(project_to_meters(points))
    return coordinates


if __name__ == "__main__":
    main()
