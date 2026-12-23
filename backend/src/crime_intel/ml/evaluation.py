"""Compare des regroupements trouvés à la vérité connue du générateur."""

from dataclasses import dataclass

import numpy as np
from sklearn.metrics import adjusted_rand_score

from crime_intel.ml.clustering import NOISE, IntArray

MIN_OVERLAP = 0.5


@dataclass(frozen=True)
class Evaluation:
    """`recovered` compte les vrais regroupements retrouvés, `precision` et `recall` portent
    sur la question « cet incident appartient-il à un regroupement ? ».
    """

    expected: int
    found: int
    recovered: int
    precision: float
    recall: float
    adjusted_rand: float


def evaluate(labels: IntArray, truth: IntArray) -> Evaluation:
    grouped, truly_grouped = labels != NOISE, truth != NOISE
    correct = int((grouped & truly_grouped).sum())
    expected = np.unique(truth[truly_grouped])
    found = np.unique(labels[grouped])
    recovered = sum(
        any(_overlap(truth == real, labels == label) >= MIN_OVERLAP for label in found)
        for real in expected
    )
    return Evaluation(
        expected=len(expected),
        found=len(found),
        recovered=recovered,
        precision=_share(correct, int(grouped.sum())),
        recall=_share(correct, int(truly_grouped.sum())),
        adjusted_rand=float(adjusted_rand_score(truth, labels)),
    )


def _overlap(first: np.typing.NDArray[np.bool_], second: np.typing.NDArray[np.bool_]) -> float:
    """Part commune (indice de Jaccard) : 1 si les deux groupes sont identiques."""
    return float((first & second).sum() / (first | second).sum())


def _share(part: int, total: int) -> float:
    return part / total if total else float("nan")
