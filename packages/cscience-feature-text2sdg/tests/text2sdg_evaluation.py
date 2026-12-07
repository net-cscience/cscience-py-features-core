import json
import unittest
from collections import Counter
from pathlib import Path

from cscience.features.text2sdg import Text2SdgConnector


def _format_labels(labels: set[str]) -> str:
    return ", ".join(label.removeprefix("SDG-") for label in sorted(labels)) or "-"


def _format_rate(numerator: int, denominator: int) -> str:
    return f"{numerator / denominator:.1%}" if denominator else "n/a"


def _print_table(headers: tuple[str, ...], rows: list[tuple[str, ...]]) -> None:
    widths = [max(map(len, column)) for column in zip(headers, *rows, strict=True)]
    separator = tuple("-" * width for width in widths)
    for row in (headers, separator, *rows):
        print(
            "  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip()
        )


class TestSdgEvaluation(unittest.TestCase):
    """Report model agreement on a developer corpus."""

    def test_evaluate_labeled_texts(self) -> None:
        corpus_path = Path(__file__).with_name("fixtures") / "text2sdg_evaluation.json"
        cases = json.loads(corpus_path.read_text(encoding="utf-8"))
        self.assertTrue(cases, "The evaluation corpus must contain at least one text.")

        hits = Text2SdgConnector().detect([case["text"] for case in cases])
        predictions: list[set[str]] = [set() for _ in cases]
        for hit in hits:
            self.assertIn(hit.document, range(len(cases)))
            predictions[hit.document].add(hit.sdg)

        true_positives: Counter[str] = Counter()
        false_positives: Counter[str] = Counter()
        false_negatives: Counter[str] = Counter()
        documents: list[tuple[str, ...]] = []
        exact_matches = 0

        for index, (case, predicted) in enumerate(
            zip(cases, predictions, strict=True), 1
        ):
            expected = set(case["expected"])
            missing = expected - predicted
            extra = predicted - expected
            true_positives.update(expected & predicted)
            false_positives.update(extra)
            false_negatives.update(missing)
            exact_matches += expected == predicted

            documents.append(
                (
                    str(index),
                    case["name"],
                    _format_labels(expected),
                    _format_labels(predicted),
                    _format_labels(missing),
                    _format_labels(extra),
                )
            )

        tp = true_positives.total()
        fp = false_positives.total()
        fn = false_negatives.total()
        print(f"\nText2SDG evaluation on {len(cases)} hand-labeled texts")
        print(
            f"Exact match: {exact_matches}/{len(cases)} "
            f"({_format_rate(exact_matches, len(cases))})"
        )
        print(
            f"Micro precision: {_format_rate(tp, tp + fp)} | "
            f"recall: {_format_rate(tp, tp + fn)} | "
            f"F1: {_format_rate(2 * tp, 2 * tp + fp + fn)}"
        )

        print("\nPer-goal results")
        goals = sorted(
            true_positives.keys() | false_positives.keys() | false_negatives.keys()
        )
        goal_rows = [
            (
                goal,
                str(true_positives[goal] + false_negatives[goal]),
                str(true_positives[goal]),
                str(false_positives[goal]),
                str(false_negatives[goal]),
            )
            for goal in goals
        ]
        _print_table(("Goal", "Expected", "Matched", "Extra", "Missed"), goal_rows)

        print("\nPer-text results (numbers are SDG IDs)")
        _print_table(
            ("#", "Text", "Expected", "Detected", "Missed", "Extra"), documents
        )


if __name__ == "__main__":
    unittest.main()
