"""Commande : python -m crime_intel.synthetic"""

import argparse
from pathlib import Path

from crime_intel.ingestion.reference import read_regions
from crime_intel.settings import settings
from crime_intel.synthetic.generator import generate

STUDY_REGION = "Dakar"


def main() -> None:
    parser = argparse.ArgumentParser(description="Génère des incidents synthétiques.")
    parser.add_argument("--count", type=int, default=12_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=settings.raw_data_dir)
    args = parser.parse_args()

    area = next(
        region.geometry
        for region in read_regions(settings.boundaries_file)
        if region.name == STUDY_REGION
    )
    dataset = generate(area, count=args.count, seed=args.seed)
    args.output.mkdir(parents=True, exist_ok=True)
    dataset.incidents.to_csv(args.output / settings.incidents_file.name, index=False)
    dataset.truth.to_csv(args.output / settings.truth_file.name, index=False)
    print(f"{len(dataset.incidents)} incidents écrits dans {args.output}")


if __name__ == "__main__":
    main()
