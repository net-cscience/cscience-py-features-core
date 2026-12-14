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
        text1 = "Statistical offices in several countries form a long-term partnership to share methods, training and infrastructure for monitoring progress on sustainable development. The project tracks capacity building and shared outputs."
        text2 = "The project tracks capacity building and shared outputs. Statistical offices in several countries form a long-term partnership to share methods, training and infrastructure for monitoring progress on sustainable development."
        texts = [text1, text2]

        hits = Text2SdgConnector().detect(texts)
        predictions: list[set[str]] = [set() for _ in texts]
        for hit in hits:
            predictions[hit.document].add(hit.sdg)

        pass


if __name__ == "__main__":
    unittest.main()
