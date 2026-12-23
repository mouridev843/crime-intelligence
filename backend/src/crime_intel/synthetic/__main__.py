"""Commande : python -m crime_intel.synthetic"""

import argparse
from pathlib import Path

from crime_intel.synthetic.generator import generate

DEFAULT_OUTPUT = Path(__file__).resolve().parents[4] / "data" / "raw"


def main() -> None:
    parser = argparse.ArgumentParser(description="Génère des incidents synthétiques.")
    parser.add_argument("--count", type=int, default=12_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    dataset = generate(count=args.count, seed=args.seed)
    args.output.mkdir(parents=True, exist_ok=True)
    dataset.incidents.to_csv(args.output / "incidents_synthetic.csv", index=False)
    dataset.truth.to_csv(args.output / "incidents_synthetic_truth.csv", index=False)
    print(f"{len(dataset.incidents)} incidents écrits dans {args.output}")


if __name__ == "__main__":
    main()
