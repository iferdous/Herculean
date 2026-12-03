"""Match predictions to labelled assertion keys without fuzzy resolution."""

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass


@dataclass(frozen=True, order=True)
class AssertionKey:
    """A versioned audit finding's matching identity within an evaluation corpus."""

    rule: str
    filing: str
    concept: str
    context: str


@dataclass(frozen=True)
class Score:
    """One-to-one match totals against the labelled benchmark."""

    matched: int
    prediction_only: int
    label_only: int

    def to_dict(self) -> dict:
        """Serialize metrics with undefined denominators represented by null."""
        predicted = self.matched + self.prediction_only
        labelled = self.matched + self.label_only
        return {
            **asdict(self),
            "precision": self.matched / predicted if predicted else None,
            "recall": self.matched / labelled if labelled else None,
            "f1": 2 * self.matched / (predicted + labelled) if predicted + labelled else None,
        }


def evaluate(labels: Counter[AssertionKey], predictions: Counter[AssertionKey]) -> dict:
    """Compute multiset scores and preserve disagreements for failure review."""
    matched, extras, misses = labels & predictions, predictions - labels, labels - predictions
    by_rule: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for col, counts in enumerate((matched, extras, misses)):
        for key, count in counts.items():
            by_rule[key.rule][col] += count
    return {
        "overall": Score(matched.total(), extras.total(), misses.total()).to_dict(),
        "rules": {rule: Score(*counts).to_dict() for rule, counts in sorted(by_rule.items())},
        "prediction_only": [dict(asdict(k), count=n) for k, n in sorted(extras.items())],
        "label_only": [dict(asdict(k), count=n) for k, n in sorted(misses.items())],
    }
